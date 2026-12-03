"""Every documented option, and whether anything outside its module chooses it.

An optional parameter with a default is a claim: that the caller may choose, and
that choosing works. A parameter no call site anywhere ever supplies has never
had that claim tested. The code that reads it runs, so coverage is satisfied,
but it only ever runs with the one value the author happened to pick. Two of the
defects found in this family of repositories were exactly that shape — a
documented parameter that only ever got its default, and was wrong for every
other value — so the question is asked mechanically here rather than
remembered.

The gate walks the package with :mod:`ast` and collects two kinds of option:

* every parameter with a default on every public function or method, and
* every field with a default on a type a caller constructs.

The second clause is the one that needs stating. A frozen dataclass this library
*returns* also has defaulted fields, and those are not offers — nobody chooses
``CoverageTest.advisory``, the test that produced it fills it in — so a result
type's defaults are not options and are not asked about. Which types are results
is read off the source rather than judged: a type named in the return annotation
of any function or method in the package is a result -- private ones included,
because a type the package builds and hands on is the package's answer whoever
builds it. ``Rate`` is the case: exported, returned by nothing public, built
only by ``outcome._rate``, and read as an offer of its ``note`` until private
returns counted. Counting them reclassified that one type and no other. That rule is worth
more than it looks. A first draft asked instead whether anything outside the
declaring module constructs the type, and under it ``GeneralisedPareto`` and
``LossTail`` became bags of options because the tests build one by hand to feed
the next function along — which is a test needing an instance, not a caller
choosing a standard error.

**Supply is counted positionally as well as by keyword.** In Python
``realised_variance(bars, Estimator.PARKINSON)`` chooses an option exactly as
``estimator=`` does, and a first draft of this probe looked only at keywords. It
reported the whole six-way estimator dispatch as unexercised while the tests
were picking all six of them positionally. A gate that cries wolf gets an
exemption list bolted onto it within a week, and then it is decoration, so the
probe resolves a call by name and counts its positional arguments against the
signature.

There is no exemption mechanism, and adding one is the first thing that will be
wanted the next time this fails. It is the wrong thing: an option nobody can be
bothered to choose once in a test is an option to delete.
"""

from __future__ import annotations

import ast
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "capstack"
SEARCH = ("src", "tests", "examples", "docs")


@dataclass(frozen=True, slots=True)
class Option:
    """One defaulted parameter or field, and where it is declared."""

    owner: str
    name: str
    module: Path

    def __str__(self) -> str:
        return f"{self.owner}({self.name}=)"


@dataclass(frozen=True, slots=True)
class Signature:
    """A callable's positional parameter names, for resolving positional calls."""

    names: tuple[str, ...]


def _sources(*directories: str) -> list[Path]:
    found: list[Path] = []
    for directory in directories:
        base = ROOT / directory
        if base.exists():
            found.extend(sorted(base.rglob("*.py")))
    return found


def _returned(annotation: ast.expr | None, into: set[str]) -> None:
    """Every bare name in a return annotation, however it is wrapped."""
    if annotation is None:
        return
    for node in ast.walk(annotation):
        if isinstance(node, ast.Name):
            into.add(node.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            # A quoted forward reference, which is how a classmethod names its
            # own class before the class exists.
            into.add(node.value.strip().strip("\"'"))
        elif isinstance(node, ast.Attribute):
            into.add(node.attr)


def _survey() -> tuple[list[Option], dict[str, Signature], set[str]]:
    """Declared options, callable signatures, and the types the package returns.

    Signatures are keyed on the *owner* -- ``Recapitalisation.of``, ``Deal.realise``
    -- and not on the bare callable name. Eleven public classmethods here are
    called ``of`` and two methods are called ``realise``; a table keyed on the
    bare name holds whichever was surveyed last, and resolves every positional
    argument at every other one against the wrong parameter list.
    """
    options: list[Option] = []
    signatures: dict[str, Signature] = {}
    results: set[str] = set()
    annotations: dict[str, set[str]] = {}
    fields: dict[str, list[tuple[str, bool]]] = {}
    declared_in: dict[str, Path] = {}

    for path in sorted(PACKAGE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf8"), str(path))

        def walk(node: ast.AST, prefix: str = "", module: Path = path) -> None:
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                    # Read before the privacy check: a private builder's return
                    # type is still something the package hands back.
                    _returned(child.returns, results)
                    if child.name.startswith("_"):
                        continue
                    arguments = child.args
                    names = [a.arg for a in [*arguments.posonlyargs, *arguments.args]]
                    if names and names[0] in ("self", "cls"):
                        names = names[1:]
                    signatures[prefix + child.name] = Signature(tuple(names))
                    required = len(names) - len(arguments.defaults)
                    for name in names[required:]:
                        if not name.startswith("_"):
                            options.append(Option(prefix + child.name, name, module))
                    for argument, default in zip(
                        arguments.kwonlyargs, arguments.kw_defaults, strict=True
                    ):
                        if default is not None and not argument.arg.startswith("_"):
                            options.append(Option(prefix + child.name, argument.arg, module))
                elif isinstance(child, ast.ClassDef):
                    if child.name.startswith("_"):
                        continue
                    declared_in[child.name] = module
                    own: list[tuple[str, bool]] = []
                    mentioned: set[str] = set()
                    for statement in child.body:
                        if isinstance(statement, ast.AnnAssign) and isinstance(
                            statement.target, ast.Name
                        ):
                            own.append((statement.target.id, statement.value is not None))
                            _returned(statement.annotation, mentioned)
                    annotations[child.name] = mentioned
                    fields[child.name] = own
                    signatures.setdefault(
                        child.name, Signature(tuple(name for name, _ in own))
                    )
                    walk(child, child.name + ".")

        walk(tree)

    # A type handed back inside something handed back is handed back too: a
    # result's own fields can name types that are never a return annotation of
    # their own, and without this closure their defaults would be read as
    # offers.
    frontier = set(results)
    while frontier:
        reached: set[str] = set()
        for name in frontier:
            for mentioned_type in annotations.get(name, set()):
                if mentioned_type not in results:
                    reached.add(mentioned_type)
        results |= reached
        frontier = reached

    for name, own in fields.items():
        if name in results:
            continue  # A type the package returns: its defaults are slots, not offers.
        for field, has_default in own:
            if has_default and not field.startswith("_"):
                options.append(Option(name, field, declared_in[name]))

    return options, signatures, results


def _owners_of(call: ast.Call, owners: dict[str, set[str]], classes: set[str]) -> set[str]:
    """The declared callables a call site could be calling.

    ``Recapitalisation.of(...)`` names its owner outright, so it resolves to
    that one callable and to no other ``of``. ``deal.realise(...)`` does not:
    the receiver is a variable, and without type inference the call could be
    any method of that name, so it resolves to every one. That errs towards
    counting an option as chosen, which is the direction a gate can afford --
    a false "chosen" hides one option, a false "unchosen" teaches its reader to
    stop believing the gate.
    """
    called = call.func
    if isinstance(called, ast.Name):
        return set(owners.get(called.id, set()))
    if isinstance(called, ast.Attribute):
        receiver = called.value
        if isinstance(receiver, ast.Name) and receiver.id in classes:
            return {f"{receiver.id}.{called.attr}"} & owners.get(called.attr, set())
        return set(owners.get(called.attr, set()))
    return set()


def _forwards(value: ast.expr, parameter: str, enclosing: frozenset[str]) -> bool:
    """Whether an argument is the enclosing function's own parameter, passed on.

    ``tolerance=tolerance`` inside the engine is the caller's value travelling
    down a call chain -- and when the outer caller chose nothing, it is the
    default travelling, which is the opposite of a choice. Whether the outer
    option was chosen is asked of the outer option, at its own call sites.

    Sharing the name is not enough. ``deal.realise(model, schedule)`` in the
    sensitivity grid passes two *locals* it has just built, which is as real a
    choice as any test makes; only a name the enclosing function itself
    receives is a forward.

    And only a *defaulted* one. ``_fees_report(deal, method)`` hands its
    ``method`` to ``deal.fee_schedule``, but nobody can call ``_fees_report``
    without choosing one -- the command line's ``--method`` is where it comes
    from -- so what travels is a choice. A parameter with a default is the case
    the rule is for: when no caller chose, what is passed on is the default.
    """
    return isinstance(value, ast.Name) and value.id == parameter and value.id in enclosing


def defaulted_parameters(arguments: ast.arguments) -> frozenset[str]:
    """The parameters of one signature that carry a default."""
    positional = [*arguments.posonlyargs, *arguments.args]
    with_default = positional[len(positional) - len(arguments.defaults) :]
    keyword_only = [
        argument
        for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True)
        if default is not None
    ]
    return frozenset(argument.arg for argument in [*with_default, *keyword_only])


def _enclosing_parameters(tree: ast.AST) -> dict[int, frozenset[str]]:
    """Each call node's id, to the defaulted parameters of the innermost function."""
    found: dict[int, frozenset[str]] = {}

    def visit(node: ast.AST, parameters: frozenset[str]) -> None:
        for child in ast.iter_child_nodes(node):
            inner = parameters
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
                inner = defaulted_parameters(child.args)
            if isinstance(child, ast.Call):
                found[id(child)] = inner
            visit(child, inner)

    visit(tree, frozenset())
    return found


def _splatting_helpers(
    tree: ast.AST, owners: dict[str, set[str]], classes: set[str]
) -> dict[str, tuple[frozenset[str], set[str]]]:
    """Functions that pass their ``**kwargs`` straight into a declared callable.

    A test fixture written ``def solve(turns, *, limit=None, **kwargs)`` that
    calls ``levered_schedule(..., **kwargs)`` makes every ``solve(tolerance=...)``
    in the file a choice of ``levered_schedule``'s tolerance. Read only as a call
    to ``solve``, which the package does not declare, it is invisible -- and two
    of the solver's convergence controls were chosen nowhere else.

    Each helper maps to its own named parameters, which a keyword at its call
    site fills instead of reaching the splat, and to the owners it splats into.
    """
    helpers: dict[str, tuple[frozenset[str], set[str]]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        splat = node.args.kwarg
        if splat is None:
            continue
        targets: set[str] = set()
        for inner in ast.walk(node):
            if not isinstance(inner, ast.Call):
                continue
            if any(
                keyword.arg is None
                and isinstance(keyword.value, ast.Name)
                and keyword.value.id == splat.arg
                for keyword in inner.keywords
            ):
                targets |= _owners_of(inner, owners, classes)
        if targets:
            arguments = node.args
            named = frozenset(
                argument.arg
                for argument in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]
            )
            helpers[node.name] = (named, targets)
    return helpers


def supply_in(
    tree: ast.AST,
    path: Path,
    owners: dict[str, set[str]],
    signatures: dict[str, Signature],
    classes: set[str],
    *,
    in_package: bool,
) -> dict[tuple[str, str], set[Path]]:
    """Every (owner, parameter) this one tree supplies.

    Taken by keyword and positionally, each positional argument counted against
    the signature of the owner it resolved to rather than of whatever callable
    happens to share its name. A forward counts only outside the package: in a
    test, ``months=months`` is a value the test chose a line earlier.
    """
    places: dict[tuple[str, str], set[Path]] = defaultdict(set)
    enclosing = _enclosing_parameters(tree) if in_package else {}
    helpers = _splatting_helpers(tree, owners, classes)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id in helpers:
            named, targets = helpers[node.func.id]
            for keyword in node.keywords:
                if keyword.arg is not None and keyword.arg not in named:
                    for owner in targets:
                        places[(owner, keyword.arg)].add(path)
        around = enclosing.get(id(node), frozenset())
        for owner in _owners_of(node, owners, classes):
            for keyword in node.keywords:
                if keyword.arg is None:
                    continue
                if in_package and _forwards(keyword.value, keyword.arg, around):
                    continue
                places[(owner, keyword.arg)].add(path)
            signature = signatures.get(owner)
            if signature is None:
                continue
            for index, argument in enumerate(node.args):
                if isinstance(argument, ast.Starred) or index >= len(signature.names):
                    break
                parameter = signature.names[index]
                if in_package and _forwards(argument, parameter, around):
                    continue
                places[(owner, parameter)].add(path)
    return places


def _classes() -> set[str]:
    found: set[str] = set()
    for path in sorted(PACKAGE.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf8"), str(path))):
            if isinstance(node, ast.ClassDef):
                found.add(node.name)
    return found


def _owner_index(options: list[Option]) -> dict[str, set[str]]:
    """Each callable's bare name, to every owner that declares an option under it."""
    index: dict[str, set[str]] = defaultdict(set)
    for option in options:
        index[option.owner.rsplit(".", 1)[-1]].add(option.owner)
    return index


def _supplied(
    options: list[Option], signatures: dict[str, Signature]
) -> dict[tuple[str, str], set[Path]]:
    """Every (owner, parameter) any call site supplies, and the files that do it."""
    owners = _owner_index(options)
    classes = _classes()
    places: dict[tuple[str, str], set[Path]] = defaultdict(set)
    for path in _sources(*SEARCH):
        tree = ast.parse(path.read_text(encoding="utf8"), str(path))
        found = supply_in(
            tree,
            path,
            owners,
            signatures,
            classes,
            in_package=path.is_relative_to(ROOT / "src"),
        )
        for key, where in found.items():
            places[key] |= where
    return places


OPTIONS, SIGNATURES, RESULTS = _survey()
SUPPLIED = _supplied(OPTIONS, SIGNATURES)


def unexercised_in(
    options: list[Option], supplied: dict[tuple[str, str], set[Path]]
) -> list[str]:
    """The options no file other than their own ever chooses."""
    found: set[str] = set()
    for option in options:
        places = supplied.get((option.owner, option.name), set())
        # An assignment inside the declaring module is usually the default being
        # written down rather than a caller choosing, so it does not count alone.
        if not places or places == {option.module}:
            found.add(str(option))
    return sorted(found)


def _unexercised() -> list[str]:
    return unexercised_in(OPTIONS, SUPPLIED)


class TestTheSurveyItself:
    def test_it_surveyed_the_source_it_claims_to_have_surveyed(self) -> None:
        # "Nothing is unexercised" passes trivially over an empty survey, so the
        # survey is asserted before the claim is made.
        assert len(_sources(*SEARCH)) > 60
        assert len(OPTIONS) > 150
        assert len(SIGNATURES) > 400
        named = {str(option) for option in OPTIONS}
        for certainly_an_option in (
            "brent_root(xtol=)",
            "npv_periodic(first_period_offset=)",
            "Grid.run(levered=)",
            "levered_schedule(opening_cash=)",
            "contractual_profile(basis=)",
        ):
            assert certainly_an_option in named

    def test_a_result_type_is_not_treated_as_a_bag_of_options(self) -> None:
        # Nobody chooses a debt period's call premium or a grid's cells: the
        # schedule that produced them filled them in. Each of these is named in
        # the return annotation of some public callable, which is the whole of
        # the rule -- not an exemption list. A type that stops being returned
        # joins the gate on the next run without anyone editing here.
        for returned in ("DebtPeriod", "DebtSchedule", "Grid", "Outcome"):
            assert returned in RESULTS
        named = {str(option) for option in OPTIONS}
        assert not [option for option in named if option.startswith("DebtPeriod(")]

    def test_a_type_only_a_private_builder_returns_is_a_result(self) -> None:
        # ``Rate`` reaches no caller through anything public, and nobody outside
        # its module constructs one; ``outcome._rate`` builds every instance.
        assert "Rate" in RESULTS
        named = {str(option) for option in OPTIONS}
        assert "Rate(note=)" not in named

    def test_a_positional_argument_counts_as_choosing(self) -> None:
        # brent_root's function and bracket are supplied positionally
        # everywhere, so a keyword-only probe would report them unexercised --
        # except that they have no defaults. The clause still matters for every
        # callable whose defaulted parameters can be reached positionally, and
        # the resolution is asserted here.
        assert SIGNATURES["brent_root"].names == ("f", "lower", "upper")
        assert ("brent_root", "f") in SUPPLIED
        # The three tolerances are keyword-only and chosen by name.
        for tolerance in ("xtol", "rtol", "max_iter"):
            assert ("brent_root", tolerance) in SUPPLIED

    def test_signatures_are_keyed_on_their_owner(self) -> None:
        # Eleven public classmethods are called ``of``. Keyed on the bare name,
        # every positional argument to any of them resolved against whichever
        # was surveyed last -- which is how ``InterestLimit.of(SATURATION_RATE)``
        # in the evidence script once read as not choosing ``rate``.
        assert SIGNATURES["InterestLimit.of"].names == ("rate", "base")
        assert SIGNATURES["Recapitalisation.of"].names[:2] == ("period", "draws")
        assert "of" not in SIGNATURES
        assert ("InterestLimit.of", "rate") in SUPPLIED


def _probe(source: str, *, in_package: bool) -> set[tuple[str, str]]:
    """Run the supply rule over a source string built for the purpose.

    The package is never mutated to test the gate: several tests choose the
    same option, so deleting one call leaves the others and the gate stays
    green for the wrong reason.
    """
    owners = {
        "of": {"Limit.of", "Event.of"},
        "realise": {"Deal.realise", "Outcome.realise"},
        "solve": {"solve"},
    }
    signatures = {
        "Limit.of": Signature(("rate", "base")),
        "Event.of": Signature(("period", "draws", "label")),
        "Deal.realise": Signature(("model", "schedule")),
        "Outcome.realise": Signature(("convention",)),
        "solve": Signature(("value", "tolerance")),
    }
    supplied = supply_in(
        ast.parse(source),
        Path("probe.py"),
        owners,
        signatures,
        {"Limit", "Event", "Deal", "Outcome"},
        in_package=in_package,
    )
    return set(supplied)


class TestTheSupplyRule:
    def test_a_named_owner_resolves_to_that_owner_alone(self) -> None:
        found = _probe("Limit.of(rate=1)", in_package=False)
        assert ("Limit.of", "rate") in found
        assert ("Event.of", "rate") not in found

    def test_a_positional_argument_resolves_against_its_own_owner(self) -> None:
        # The same position means a different parameter on each ``of``.
        assert _probe("Limit.of(1)", in_package=False) == {("Limit.of", "rate")}
        assert _probe("Event.of(1, [])", in_package=False) == {
            ("Event.of", "period"),
            ("Event.of", "draws"),
        }

    def test_an_unknown_receiver_resolves_to_every_method_of_that_name(self) -> None:
        found = _probe("deal.realise(convention=1)", in_package=False)
        assert ("Outcome.realise", "convention") in found
        assert ("Deal.realise", "convention") in found

    def test_the_same_name_on_another_callable_is_not_supply(self) -> None:
        # ``months=`` at a period helper chose nothing on a model method.
        assert _probe("helper(tolerance=1)", in_package=False) == set()

    def test_a_defaulted_parameter_passed_on_is_not_a_choice(self) -> None:
        source = "def outer(tolerance=1e-9):\n    return solve(0, tolerance=tolerance)\n"
        assert ("solve", "tolerance") not in _probe(source, in_package=True)
        positional = "def outer(tolerance=1e-9):\n    return solve(0, tolerance)\n"
        assert ("solve", "tolerance") not in _probe(positional, in_package=True)

    def test_a_required_parameter_passed_on_is_a_choice(self) -> None:
        # Nobody can call ``outer`` without choosing a tolerance.
        source = "def outer(tolerance):\n    return solve(0, tolerance=tolerance)\n"
        assert ("solve", "tolerance") in _probe(source, in_package=True)

    def test_a_local_of_the_same_name_is_a_choice(self) -> None:
        source = (
            "def grid(deal):\n"
            "    model, schedule = build()\n"
            "    return deal.realise(model, schedule)\n"
        )
        found = _probe(source, in_package=True)
        assert {("Deal.realise", "model"), ("Deal.realise", "schedule")} <= found

    def test_a_forward_written_in_a_test_is_a_choice(self) -> None:
        # Outside the package, ``tolerance=tolerance`` is a value the test set
        # a line earlier.
        source = "def check(tolerance=1e-3):\n    solve(0, tolerance=tolerance)\n"
        assert ("solve", "tolerance") in _probe(source, in_package=False)

    def test_a_keyword_reaching_a_callable_through_a_helpers_splat_is_supply(self) -> None:
        source = (
            "def fixture(value, *, tolerance=None, **kwargs):\n"
            "    return Limit.of(value, **kwargs)\n"
            "fixture(1, base=2, tolerance=3)\n"
        )
        found = _probe(source, in_package=False)
        assert ("Limit.of", "base") in found
        # The helper's own parameter is filled at the helper and never reaches
        # the splat, so it is not a choice of the callable behind it.
        assert ("Limit.of", "tolerance") not in found

    def test_a_helper_without_a_splat_passes_nothing_on(self) -> None:
        source = "def fixture(value):\n    return Limit.of(value)\nfixture(base=2)\n"
        assert ("Limit.of", "base") not in _probe(source, in_package=False)

    def test_a_starred_argument_ends_positional_resolution(self) -> None:
        assert _probe("Event.of(1, *rest)", in_package=False) == {("Event.of", "period")}

    def test_defaulted_parameters_reads_both_kinds_of_default(self) -> None:
        function = ast.parse("def f(a, b=1, *, c, d=2): pass").body[0]
        assert isinstance(function, ast.FunctionDef)
        assert defaulted_parameters(function.args) == {"b", "d"}

    def test_an_option_supplied_only_in_its_own_module_is_unexercised(self) -> None:
        here = Path("module.py")
        option = Option("solve", "tolerance", here)
        assert unexercised_in([option], {}) == ["solve(tolerance=)"]
        assert unexercised_in([option], {("solve", "tolerance"): {here}}) == [
            "solve(tolerance=)"
        ]
        assert unexercised_in([option], {("solve", "tolerance"): {Path("test.py")}}) == []


#: The options supply keyed on the owner found unchosen, while each is chosen
#: or deleted. Pinned exactly rather than as a ceiling: an option that joins
#: fails, and so does one that is chosen and left here, so the set can only
#: shrink and cannot hide a newcomer. When it is empty it is deleted, and the
#: assertion below becomes ``== []`` again.
OUTSTANDING = frozenset(
    {
        "AddOn.of(growth=)",
        "Recapitalisation.of(label=)",
        "Tranche.undrawn_at(index=)",
        "contractual_profile(basis=)",
    }
)


class TestEveryOptionIsChosenSomewhere:
    def test_none_is_left_only_ever_at_its_default(self) -> None:
        assert sorted(set(_unexercised()) - OUTSTANDING) == []

    def test_nothing_chosen_is_still_listed_as_outstanding(self) -> None:
        assert sorted(OUTSTANDING - set(_unexercised())) == []
