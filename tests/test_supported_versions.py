"""The supported Python versions are written down in four places.

The CI matrix is the only one that is checked by running anything. The
classifiers tell the package index, `requires-python` tells pip, and the README
tells a reader, and none of those three was compared with the matrix or with
each other. Adding an interpreter to CI and forgetting the classifier, or
raising the floor and leaving the README promising the old one, would pass
every other test here.

Everything is read as text rather than through `tomllib` or a YAML parser, so
the file runs on the oldest supported interpreter too, which has neither.
"""

from __future__ import annotations

import re
from itertools import pairwise
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CI = ROOT / ".github" / "workflows" / "ci.yml"
PYPROJECT = ROOT / "pyproject.toml"
README = ROOT / "README.md"
PAGES = ROOT / "docs" / "pages.py"

pytestmark = pytest.mark.skipif(
    not (CI.exists() and PYPROJECT.exists() and README.exists() and PAGES.exists()),
    reason="needs the source tree, not an installed copy",
)

Version = tuple[int, int]

#: How many README sentences state the supported range today.
RANGES_STATED = 1


def parse(text: str) -> Version:
    major, minor = text.split(".")
    return int(major), int(minor)


def written(version: Version) -> str:
    return f"{version[0]}.{version[1]}"


def matrix_versions(workflow: str) -> list[Version]:
    """The interpreters the test matrix runs, in the order written."""
    found = re.findall(r"^\s*python-version:\s*\[([^\]]*)\]", workflow, re.MULTILINE)
    assert len(found) == 1, f"expected one matrix line, found {len(found)}"
    return [parse(item.strip().strip("\"'")) for item in found[0].split(",") if item.strip()]


def single_versions(workflow: str) -> list[Version]:
    """Interpreters pinned by the jobs outside the matrix."""
    return [
        parse(value)
        for value in re.findall(
            r"^\s*python-version:\s*[\"'](\d+\.\d+)[\"']\s*$", workflow, re.MULTILINE
        )
    ]


def classifier_versions(pyproject: str) -> list[Version]:
    return [
        parse(value)
        for value in re.findall(r'"Programming Language :: Python :: (\d+\.\d+)"', pyproject)
    ]


def requires_floor(pyproject: str) -> Version:
    found = re.findall(r'^requires-python\s*=\s*">=\s*(\d+\.\d+)"\s*$', pyproject, re.MULTILINE)
    assert len(found) == 1, f"expected one requires-python, found {found}"
    return parse(found[0])


def readme_ranges(readme: str) -> list[tuple[Version, Version]]:
    return [
        (parse(low), parse(high))
        for low, high in re.findall(r"Python (\d+\.\d+) through (\d+\.\d+)", readme)
    ]


def readme_floors(readme: str) -> list[Version]:
    return [parse(value) for value in re.findall(r"Python (\d+\.\d+) or (?:newer|later)", readme)]


def contiguous(versions: list[Version]) -> bool:
    """Consecutive minor releases of one major version, ascending."""
    return all(later == (earlier[0], earlier[1] + 1) for earlier, later in pairwise(versions))


# -- the probes, against inputs built for the purpose ---------------------------


def test_the_matrix_probe_reads_one_list() -> None:
    workflow = 'matrix:\n        python-version: ["3.10", \'3.11\', "3.12"]\n'
    assert matrix_versions(workflow) == [(3, 10), (3, 11), (3, 12)]
    with pytest.raises(AssertionError):
        matrix_versions(workflow + 'other:\n  python-version: ["3.9"]\n')


def test_the_single_version_probe_ignores_the_matrix_and_the_reference() -> None:
    workflow = (
        '  python-version: ["3.10", "3.11"]\n'
        '  python-version: "3.11"\n'
        "  python-version: ${{ matrix.python-version }}\n"
    )
    assert single_versions(workflow) == [(3, 11)]


def test_the_probes_compare_minor_versions_as_numbers() -> None:
    """3.10 is newer than 3.9, which a string comparison gets backwards."""
    assert parse("3.10") > parse("3.9")
    assert contiguous([(3, 9), (3, 10), (3, 11)])
    assert not contiguous([(3, 10), (3, 12)])
    assert not contiguous([(3, 11), (3, 10)])


def test_the_readme_probes_find_ranges_and_floors() -> None:
    text = "on Python 3.10 through 3.14, Python 3.10 or newer, Python 3.11 or later"
    assert readme_ranges(text) == [((3, 10), (3, 14))]
    assert readme_floors(text) == [(3, 10), (3, 11)]


# -- the checks, against this repository ---------------------------------------


def test_the_matrix_is_consecutive_releases() -> None:
    """A gap would leave an interpreter promised everywhere and run nowhere."""
    versions = matrix_versions(CI.read_text())
    assert len(versions) >= 2
    assert contiguous(versions), [written(v) for v in versions]


def test_the_floor_pip_enforces_is_the_oldest_interpreter_tested() -> None:
    assert requires_floor(PYPROJECT.read_text()) == matrix_versions(CI.read_text())[0]


def test_the_classifiers_name_exactly_the_interpreters_tested() -> None:
    assert classifier_versions(PYPROJECT.read_text()) == matrix_versions(CI.read_text())


def test_every_single_version_job_runs_on_a_tested_interpreter() -> None:
    workflow = CI.read_text()
    singles = single_versions(workflow)
    assert singles, "expected the lint and package jobs to pin an interpreter"
    assert set(singles) <= set(matrix_versions(workflow))


def test_every_range_the_readme_states_is_the_matrix() -> None:
    versions = matrix_versions(CI.read_text())
    ranges = readme_ranges(README.read_text())
    # Finding fewer than the sentences that state it today would let this pass
    # by reading nothing.
    assert len(ranges) >= RANGES_STATED
    assert all(found == (versions[0], versions[-1]) for found in ranges), [
        f"{written(low)} through {written(high)}" for low, high in ranges
    ]


def test_every_floor_the_readme_states_is_the_one_pip_enforces() -> None:
    floors = readme_floors(README.read_text())
    assert floors, "expected the installing section to state a floor"
    assert set(floors) == {requires_floor(PYPROJECT.read_text())}


def test_the_floor_the_site_states_is_the_one_pip_enforces() -> None:
    """The documentation site's front page says it too, from its generator."""
    floors = readme_floors(PAGES.read_text())
    assert floors, "expected the site's install paragraph to state a floor"
    assert set(floors) == {requires_floor(PYPROJECT.read_text())}
