# Roadmap

The engine is built from the bottom up: the arithmetic first, then the deal, then
the schedule that makes an LBO an LBO, and finally the reporting that a deal team
would actually read.

## Phase 1 — Numerics core

- [x] Decimal money type with an explicit rounding policy
- [x] Day-count conventions (ACT/365F, ACT/360, 30/360 US, ACT/ACT ISDA)
- [x] Period grids: annual, semi-annual, quarterly, monthly, with end-of-month handling
- [x] Discounting, NPV, and a dated cash-flow stream
- [x] IRR by bracketed root-finding, XIRR for irregular dates, MoIC and CAGR

## Phase 2 — The transaction

- [x] Entry valuation: enterprise value from an EBITDA multiple, the equity bridge
- [x] Sources and uses that balance exactly, with the sponsor equity as the plug
- [x] Transaction fees, financing fees and original issue discount
- [x] Deal files, so a transaction can be described once and reused
- [x] Opening balance sheet after the recapitalisation

## Phase 3 — Operating model

- [x] Driver series: constants, explicit values, and ramps between two points
- [x] Driver-based revenue and margin build
- [x] Depreciation, amortisation and capital expenditure schedules
- [x] Net working capital as a function of revenue, and the cash effect of its change
- [x] Cash taxes with net-operating-loss carryforward, including the usage cap
- [x] Unlevered free cash flow

## Phase 4 — Capital structure and the debt schedule

- [x] Tranche model: revolver, term loans, notes, mezzanine, seller paper
- [x] Mandatory amortisation, PIK accrual and cash interest
- [x] Cash sweep waterfall by seniority, with pro-rata treatment inside a class
- [x] Resolution of the interest/balance circularity by damped iteration

## Phase 5 — Covenants

- [x] Leverage, interest coverage and fixed-charge coverage tests
- [x] Headroom measurement and breach detection with the period identified
- [x] Sweep percentages stepping with a leverage grid

## Phase 6 — Returns

- [x] Exit valuation and the equity bridge at exit
- [x] IRR and MoIC per security, including preferred returns
- [x] Value-creation attribution: EBITDA growth, multiple change, debt paydown

## Phase 7 — Analysis and reporting

- [x] Two-dimensional sensitivity grids over entry and exit assumptions
- [x] Command line over the whole engine
- [x] Investment committee report
- [x] Break-evens: where the case stops clearing its tests
- [x] Worked examples checked into the test suite

## Phase 8 — The rest of the equity, and the things that happen during a hold

The first seven phases assume a deal is done once, held flat and sold once. Most
are not. The next layer is the events that happen in between, and the parts of
the equity that only exist because somebody has to be paid to run the business.

- [x] Management incentive plan: an option pool, its strike, and the dilution it
      lands on the common at exit
- [x] A ratchet, so the pool's share of the residual steps with the sponsor's
      own return rather than sitting flat
- [x] Dividend recapitalisation mid-hold: a distribution funded by new debt, and
      the effect on the return of getting paid early
- [x] Add-on acquisitions: a purchase during the hold, funded from cash or from
      an incremental facility, and its effect on the blended entry multiple
- [x] Refinancing an existing tranche, including the call premium and the
      unamortised financing fees written off
- [x] A stub period at close, so a deal signing in November is not modelled as
      though it closed on the first day of the year
- [x] Contractual amortisation on face drawn after close. Amortisation is a
      fraction of original face, which is right for paper placed at close and
      leaves a delayed-draw facility repaying nothing however much is drawn on
      it later
- [x] An amortisation schedule for capitalised financing fees, so the balance
      written off at a refinancing is derived rather than stated in the file

## Phase 9 — Sub-annual grids, and the facilities a file cannot yet describe

Everything above is exercised on annual grids. The engine builds quarterly and
monthly ones, and two things stop them being trustworthy on a leveraged deal.

- [x] Leverage and coverage measured on a trailing twelve months rather than on
      the period. On a quarterly grid the ratios divided a whole debt balance by
      one quarter's earnings and read four times too high, which was not a
      presentational problem but a covenant that breached in every period. The
      cash sweep stepped on the same figure and sat at its top rate for a whole
      hold. A date with fewer than twelve months behind it does not certify
- [x] A delayed-draw or acquisition facility described as a commitment rather
      than as a term loan with nothing drawn. A commitment was only legal on a
      revolver, so a ticking fee could not be charged on undrawn capacity and a
      draw could not be checked against the capacity that exists. A term
      commitment states an availability period, ticks on the face not yet taken
      down, and does not come back when it is repaid
- [x] An annual assumption applied to a sub-annual grid. A growth rate stated
      annually was applied once per period rather than compounded across the
      year, a whole period booked a full year of trading rather than its share
      of one, an assumption series was read by column rather than by year, and
      contractual amortisation written per year was charged per period. The four
      together made a quarterly grid a different and much better business than
      the annual grid built from the same file
- [x] A file that means the same thing on any frequency. Maturities, add-on
      closing periods and first test dates were stated as period numbers, so a
      file moved from an annual grid to a quarterly one had to restate every one
      of them or the paper matured a year and a half early. A date can now be
      stated in years and resolved against the grid, and an assumption series is
      expanded over the years of the case rather than over its columns
- [x] Automated checks on every push. The suite and the type checker are run by
      hand, which is enough for one pair of eyes and not enough for two —
      settled in phase 10, where the workflow landed

## Phase 10 — The work runs somewhere other than one machine

- [x] A parametrised sweep that renders `--help` for the root parser and every
      subcommand, since a help string is expanded only when it is displayed
      and nothing had displayed one
- [x] Commands enumerated by walking the parser, recursively, rather than
      listed by hand
- [x] A completeness check that every argument carries help at all — it passes
      today, and exists so that it keeps passing
- [x] Continuous integration: the suite on 3.11, 3.12 and 3.13, which is the
      range the project claims to support
- [x] `mypy --strict` over source and tests
- [x] The wheel built, installed into a clean environment, and driven through
      a whole deal — the waterfall, the covenant tests, the exit and the memo
      — rather than only imported
- [x] The help sweep run against that installed wheel
- [x] Lint: `ruff check` under the configuration the sibling projects use
      reported 69 findings, led by 21 `zip` calls with no explicit `strict=`
      and 12 long lines. Worth its own pass rather than a drive-by, since one
      of them (`RUF032`, a `Decimal` built from a float literal) might have
      been a defect rather than a style point — cleared in phase 11, where it
      turned out to be the one finding worth keeping and is now exempted at
      the line with the reason.

## Phase 11 — The linter runs, and the backlog behind it is gone

- [x] A `[tool.ruff]` section matching the sibling projects, so a habit learnt
      in one of them is the habit this one wants too
- [x] Seventy-three findings cleared, in commits grouped by what they were
      rather than by which file they were in
- [x] `strict=True` or `itertools.pairwise` on all twenty-one zips: `zip` stops
      at the shorter sequence, so a cash flow vector one element longer than
      its time vector produces an NPV silently missing a flow
- [x] Six exceptions renamed to the family's `Error` suffix, after checking
      that the obvious rename for one of them would have made a class its own
      parent
- [x] `match=` patterns in `pytest.raises` declared as regex or escaped as
      text; four were looser than they read, and one of those is a test about
      an error message naming two rates of return
- [x] The `Decimal(float)` finding exempted rather than fixed, with the reason
      at the line: the binary value of 0.1 is what `money()` exists to avoid
      producing, so the test has to construct it to compare against it
- [x] A superseded annualisation deleted from the revenue build-up, and the
      choice it lost to stated as two tests rather than as a comment —
      including one asserting the two candidates differ on this case, since
      otherwise the first would distinguish nothing
- [x] The lint step added to CI only once the tree was green, because a lint
      step on a red tree is a step somebody turns off

## Phase 12 — Installable, and a front page a reader can check

- [x] An SPDX licence expression with `license-files`, so the terms reach the
      artefact and not only the repository — the `license = {text = "MIT"}`
      table it replaced had no equivalent, and the repository had no licence
      file at all, so every wheel this project could have built claimed MIT
      and shipped none of it
- [x] `py.typed` inside the package, since the annotations were there and
      nothing downstream was allowed to read them: in a checkout a type
      checker reads them off the files and everything looks fine, while a
      consumer who installed the package gets none
- [x] `--version`, read off `__version__` rather than restated, so the two
      cannot disagree
- [x] A distribution name that is not the import name, because `capstack` on
      the index is an unrelated library. It publishes as `capstack-lbo` with
      the import name, the binary and every identifier unchanged, and a
      console-script alias so that invoking the distribution name resolves
      rather than failing
- [x] Metadata tests over the things that break an install rather than a
      calculation: the version agreeing between the attribute, the installed
      distribution and `pyproject.toml` in the checkout — the last because an
      editable install's metadata is a snapshot and the first two agree on a
      tree that has already moved on
- [x] The split name asserted in both directions, since renaming the
      distribution back would fail an upload against a project nobody here
      owns, which is a confusing thing to debug from a build log
- [x] Both artefacts built, passed `twine check --strict`, installed into
      clean environments and driven through a whole memo — two code paths, so
      checking one proves nothing about the other
- [x] A tag-driven release holding `id-token: write` and nothing else, split
      from the build so the job with the publishing identity checks out no
      code and runs none of this project's; the tag checked against the
      declared version first, because an index will not let a version be
      re-uploaded once it has been taken
- [x] A front page that opens with what was checked and against what, with
      the two closed-form rows first: the ambiguous-IRR stream is a quadratic
      whose discriminant is a perfect square, so its roots are exactly 20% and
      30% and the solver — which scans for sign changes and knows nothing
      about quadratics — agreeing to 1.5e-13 is a statement about the solver
- [x] The other three rows asserted as equality rather than as a tolerance,
      because a funding table out by a few thousand on a billion has a missing
      line item and a tolerance would hide exactly the error the table exists
      to catch
- [x] The grid's axes built around the file's own values, so the base cell
      exists by construction: a first draft used 9/10/11 against a deal struck
      at 9.75 and found no base cell to compare
- [x] The figures pinned from the document's side as well, so a deleted row
      fails and not only a moved number, with the whole rendered row checked
      rather than the label and the value separately
- [x] The value direction deliberately not scanned, since looking for a number
      in the document cannot tell which number it found and two figures in a
      table of five can be close enough to pass against the wrong one
- [x] `examples` inside the mypy scope, since a script that decides whether a
      release is honest should be held to the standard of the library it
      measures
- [x] A first release on the index: `capstack-lbo` 0.1.0, wheel and sdist,
      published by the tag-driven workflow once the publisher was registered

## Phase 13 — Tax the business as it is actually financed

- [x] A tax layer taking an interest series rather than a capital structure,
      so the computation is a pure sequential pass over periods and can be
      driven by interest written down by hand instead of by a solver
- [x] Taxable income as EBIT less the interest actually deducted, which is the
      line the operating case cannot produce for itself: it is unlevered on
      purpose, and taxing EBIT is the right thing for it to do
- [x] A cap on the deduction, because a leveraged deal is exactly where such a
      cap binds — the threshold measured rather than restated, and read as
      structure: 3.75 turns of leverage at an 8% blended coupon on an EBITDA
      base, 3.00 on an EBIT base, against sponsor structures struck at five
- [x] Both earnings bases, since the same deal passes on one and binds on the
      other and both are live regimes; the EBIT threshold is the EBITDA one
      scaled by EBIT's share of EBITDA, so it is capital intensity rather than
      leverage that moves it
- [x] Disallowed interest carried in a pool and tested again next period
      alongside next period's interest, rather than lost — and the case where
      the structure never generates the headroom to absorb it, which is the
      usual one
- [x] Interest offered to the cap whether paid in cash or accrued, with the
      regime that waits for the cash deferring the accrued part to the pool
      instead of discarding it
- [x] The cap struck against earnings taken before relief, which fixes its
      order against the loss pool: the cap first, the carried-forward loss
      against what the deduction leaves behind. The reversal is a different
      cash tax and a different closing pool in every period where both bite,
      and the case that distinguishes them is in the suite
- [x] The saving carried as a difference against the same period computed with
      no deduction from the same opening pool. Deduction times rate is right
      only where the period is profitable on both measures and unsheltered; it
      is kept alongside as the naive figure so the two can be compared rather
      than argued about
- [x] Both pool movements asserted as equalities rather than tolerances, since
      the arithmetic is exact and a tolerance would hide the error the identity
      exists to catch
- [x] Zero interest checked against the operating model's own tax line, period
      by period, so the new path is cross-checked against the one already in
      the model rather than only against itself
- [x] The circularity closed: the deduction frees cash, the cash repays debt,
      the smaller balance earns less interest, and the smaller interest earns
      a smaller deduction. A fixed point between two whole-hold passes rather
      than inside the schedule's per-period one, because both pools carry
      forward; it takes a callable that runs a schedule for a cash-flow series,
      so recapitalisations, add-ons and refinancings stay where they already
      work and the solve never learns they exist
- [x] Convergence measured rather than promised: every structure from zero to
      eight turns, at coupons from 4% to 20%, settles in at most six passes,
      and the solve reports the residual it stopped on
- [x] The solve checking its own counterfactual before it starts, since the
      saving credited to the cash flow is a difference against the operating
      case's own tax line and a policy at another rate would measure it off the
      wrong base
- [x] What is returned being one pass rather than an average of several:
      re-running each shipped deal's schedule on the cash flows the solve
      returns reproduces its interest exactly, and breaking that deliberately
      moved it by 2.4e-06
- [x] The two results a reader would not guess. A binding cap damps the
      circularity, because it pins the deduction to earnings and leaves the
      loop no gain: a saturated structure settles in two passes on a residual
      of exactly zero. And past saturation a turn of leverage buys no further
      deduction at all — four structures from six turns to eight deduct the
      same amount and pay the same cash tax to the last place, differing only
      in the debt they leave behind
- [x] The corollary stated rather than buried: the saving is the wrong way to
      price the cap, because deferring a deduction leaves debt outstanding to
      earn more interest that is itself deducted, so a capped run can book a
      larger saving and a lower cash tax while leaving the equity behind more
      debt
- [x] The whole thing reachable from the command line and from a deal file,
      with the cap's rate and its earnings base in the operating block
- [x] Two of the front page's rows carrying it, both gated: the settled solve
      across the shipped deals, and the saturation equality with the spread of
      the debt beside it, so the equality is not vacuous

## Phase 14 — The returns reflect the tax the structure pays

- [x] A case runnable on either tax basis, with the settled solve kept on it
      so a metric or a grid can read the tax as well as the schedule
- [x] The basis opt-in rather than the new default, because flipping it would
      move every reported return in the repository including the worked
      example's hand-computed figures, and which convention a model runs under
      is a modelling decision rather than a defect
- [x] The regression guard parametrised over every shipped deal and asserted
      against `deal.schedule` itself rather than against recorded figures, so
      it stays true as the engine changes
- [x] The saving stated in the unit the question is asked in: 90 to 189 basis
      points of return across the shipped deals, measured by the gate
- [x] The finding behind that figure, which arrived as a failing test. It
      asserted the obvious thing — that the equity gains exactly the cash tax
      the structure saved — and the equity gains more, 1.09 to 1.15 times it.
      The saved cash is swept against the debt, and debt repaid early does not
      accrue the interest it would otherwise have accrued, so the equity
      collects the saving and the interest the saving avoided
- [x] The identity that does hold asserted alongside it: the gain is the debt
      the business no longer owes plus the cash it is holding, since the basis
      moves neither the exit multiple nor the EBITDA it is struck on
- [x] Reachable from the command line, saying which basis it ran on rather
      than quietly running one, with the flag's help carrying what it is worth
- [ ] Whether the levered basis should become the default, which moves every
      reported figure in the repository and is a decision rather than a task

## Phase 15 — The cap as a surface

- [x] A grid runnable on either tax basis, passed down to every cell, since a
      grid is what a deal is actually priced off and the basis moves it by more
      than the width of most of the bands such a table is read for
- [x] The cap on an axis, as a level rather than a shift, so a surface can be
      drawn over leverage and the cap together
- [x] Cells able to report the cash tax and the saving, both guarded the way
      the covenant cushion is already guarded: refused up front with a message
      naming what to do, because on the unlevered basis the saving is zero by
      construction and the grid would be a table of identical excuses
- [x] Saturation visible as a shape rather than inferred from two numbers. At
      a cap tight enough to bind everywhere the saving column is identical from
      four turns to eight — to the last digit, on exact arithmetic — and at a
      loose cap it rises throughout. At the regime's own rate the column rises
      and then flattens, which locates the saturation point
- [x] The second exact relation that falls out of it: a saturated deduction is
      the sum of rate times earnings, so the saving is exactly proportional to
      the cap. Doubling the cap doubles the saving with no remainder
- [x] The flatness checked against its own opposite, since a column that does
      not move might be a grid ignoring its row axis rather than a finding
- [x] Reading the cap off a file that caps nothing refused rather than given an
      invented centre, while flexing a deal *onto* a cap is allowed, because
      what a cap would cost a structure underwritten without one is the
      question most worth asking of it

## Phase 16 — A front page, printed by the engine

- [x] A generated site, not a written one: the generator returns strings and
      touches no filesystem, so the tests call it directly and one thin entry
      point writes `site/`
- [x] The memo on it, rendered from the `Report` the engine assembles rather
      than from the text the command line prints. Formatting happens where a
      section is assembled, so the figures reaching HTML are the same strings a
      terminal shows — a page that re-rounded them would be a second opinion
      about the same number
- [x] A sensitivity grid whose cells are rebuilds, shaded by rank, with the
      figure printed in every cell. The shade says where a cell sits in the
      measured range and nothing else, because a colour scale is not a number
      and a committee reads the number
- [x] An unreachable cell marked rather than left blank, since a blank cell in
      a sensitivity table reads as zero, which on a return says something very
      different from "this could not be valued"
- [x] Every figure from `examples/evidence.py`, every count off the thing it
      counts, and a test that fails in both directions
- [x] The site built on every branch, not only when it publishes: a generator
      that cannot run is a front page that silently stops being republished
- [x] Eleven ways of breaking the page, eleven caught — after the first sweep
      found that one of the assertions could not fail. It checked that
      unreachable cells are marked, against a grid that reaches every cell, so
      both sides were zero; removing the marking entirely changed no output.
      That path and the breach flag are checked on a grid built to have both

## Phase 17 — Amounts in messages read like amounts

- [x] A single way to write an amount in a sentence: two decimal places,
      thousands separators, no exponent, negative zero written as zero
- [x] Every amount that reaches a raised message put through it, found by
      walking the AST of `src/` for raises whose message is an f-string rather
      than by fixing the one that was noticed — thirteen sites across six
      modules
- [x] The three values in messages that are *not* amounts left alone, because
      writing them as money would be the same mistake pointing the other way: a
      solve residual that says how far from settling the solve was (0.00 is the
      one value it was not), a funding share that fires precisely because it is
      not one, and a rate
- [x] The whole memo for every shipped deal asserted free of a thirty-four
      digit context — the layer the fault was visible at, and the only one that
      would have caught it, because the break-even search catches a refusal and
      *prints* it, and nothing below that layer knew those messages were being
      read rather than raised
- [x] Eight ways of putting it back, eight caught, after the first sweep of
      eight caught six: the refinancing shortfall had no test at all and the
      over-drawn commitment message is a different site from the tranche
      validation that looked like it covered it

## Phase 18 — A year behind a date

- [x] A trailing window judged complete by whether its periods cover the
      interval, with the clamping applied in the direction the grid was built
      in, rather than by an equality against a date re-derived from a closing
      date that may itself have been clamped
- [x] The three grids that trip it — a monthly and a quarterly grid whose
      boundary falls on 29 February, and any window shorter than a year on a
      grid anchored on the 31st — pinned as cases
- [x] The one-directional claim swept rather than argued: every close day,
      three frequencies, four window lengths, a window reported complete
      checked against the shortest run of that many calendar months there is,
      and the periods each window holds asserted unchanged
- [x] What it was costing, measured on a deal rather than described: a quarter
      of sweep held off, 83.72 more debt outstanding and 6.28 more interest
- [x] A known-gaps list, which this repository did not have and which is how
      the last four defects in its siblings were found — paired with a test that
      checks each gap is still a gap, so closing one breaks the list rather than
      leaving a line behind that used to be true

## Phase 19 — Options nobody had chosen

- [x] `brent_root`'s three keyword options bounded, because an unmeetable
      tolerance turned a sound bracket into an apparent convergence failure:
      `xtol=0.0` and any negative `xtol` make the exit test unsatisfiable and
      the fallback step stop moving, so the budget drained and the error named
      the bracket rather than the tolerance
- [x] The floor for `rtol` set at the representable one — four epsilons, below
      which the relative term asks for a distance finer than the spacing of the
      floats it measures — so the shipped default is admitted unchanged and no
      result in the package moves
- [x] A `max_iter` below one reported as a caller error rather than as a budget
      that drained, and every one of the three guards written so a NaN is
      refused by the same comparison
- [x] Each option then chosen by a test with a value that moves the answer,
      rather than passed and ignored: the default lands 4.13e-14 from the root
      and `xtol=1e-3` lands 1.42e-04 from it, seven iterations do not converge
      on the bracket where eight do, and `rtol` moves the quadratic at 1e-6 and
      the flat cube at 9e-15
- [x] The first reading of `rtol` corrected rather than quietly dropped: it was
      measured on linear functions, where the secant step is exact and the
      method returns before either tolerance is consulted, so the fixture was
      blind to its own subject. The claim that survives is about the defaults —
      the absolute half dominates over every bracket here, all of them rates
      bounded by 100 — and the trap is recorded as a test

## Phase 20 — A gate for the options, and the one it found

- [x] The unchosen-option probe from the sibling repositories, which this
      repository did not have: 181 defaulted parameters and fields over 71
      files, against 453 signatures, each required to be supplied by something
      outside the module that declares it
- [x] Its result rule read off the source rather than listed, so a type named
      in any public return annotation has its defaults treated as slots —
      `DebtPeriod`'s call premium and damping flag are not offers — and a type
      that stops being returned joins the gate with no edit to the gate
- [x] The one option it reports, `npv_periodic(first_period_offset=)`, chosen
      for the first time. The arithmetic was correct, so it is exercised rather
      than changed: a positive offset is exactly a run of leading zeros,
      measured exact in 288 of 288 cases
- [x] That identity an equality and the scaling identity a bound, on purpose —
      per-term discounting and dividing the finished total are different
      associations and the 34-digit context is not associative. Worst residue
      over six rates, six streams and nineteen offsets: 2e-29 absolute, 1.5e-33
      relative, so the bound is relative and both halves are asserted
- [x] The first draft of the negative-offset case made that mistake itself, as
      an equality that fails at offset -2 by 1e-32; it is now a strict ordering
      plus the one-period identity to the same bound
- [x] The gate's own weakness measured and written into it rather than left to
      be found again: supply is counted by parameter name anywhere in the tree,
      so `tolerance=tolerance` forwarded down a call chain reads as a caller
      choosing. Keying supply on the owning callable raises the count here from
      one to twenty-four, and that stricter probe is its own piece of work

## Phase 21 — What the modules declare, the package carries

- [x] `fees` wired into the package root: it had no import line in
      `__init__.py`, so `Deal.fee_schedule` took a `FeeMethod` and returned a
      `FeeSchedule` and neither could be named from `import capstack`
- [x] The other 29 names ten modules declared public and the root dropped,
      among them `Numeric`, `LeveredSolution`, `solve_levered`, and
      `TaxCircularityError`, which `Deal.levered` raises and so could not be
      caught by name
- [x] `tests/test_surface.py`, recomputing the surface from each module's own
      `__all__`: every declared name at the root, a missing module reported as a
      module, every root entry present and listed once, and every module
      carrying an `__all__` at all
- [x] The symptom checked directly: a capstack type in the signature of
      anything reachable from the root is itself reachable from the root. On the
      previous root it reported seven signatures, two returning a
      `TrailingWindow` and a third taking one

## Phase 22 — Every module declares what it defines

- [x] Three names removed that had been defined and never read since the
      commit that added them: `transaction.LineKind`, and `sensitivity`'s
      `NO_SHIFT` and `UNCHANGED`
- [x] The funding-table labels `SourcesAndUses.source` and `.use` look lines up
      by, and the three notes `CovenantObservation.note` carries when a ratio
      has no value, declared and at the root, so a caller need not retype
      `"Sponsor equity"`
- [x] Twenty-two documented defaults, solver bounds and precision constants
      declared — most the default of a public parameter, or a bound a public
      docstring names, as `irr_periodic` names `[RATE_FLOOR, RATE_CEILING]`
- [x] The surface gate an equality: the root is exactly the union of the
      modules' declarations plus `__version__`, and each module's `__all__`
      holds every public top-level name its source defines, read with `ast`
      because 31 of the 34 are bare strings, numbers, tuples or `Decimal`s
      that carry no `__module__` naming capstack
- [x] Two cases the equality cannot see, each its own check: one name declared
      by two modules, and a public name bound inside a top-level block where
      the probe does not look

## Phase 23 — The two day-count options, chosen

- [x] `Outcome.realise(convention=)` and `OperatingModel.project(day_count=)`,
      the two options that select a convention and had only ever run at
      ACT/365F, traced first: each is read at every site that needs it, and
      nothing re-measures a stub or a holding period on a default later
- [x] Both chosen with each of the other three conventions and checked against
      identities rather than "the number moved": the money multiple identical to
      the last digit, the holding period the convention's year fraction, the
      rate compounding to the multiple over that count of years, the preferred
      claim moving by exactly 1.08 to the extra years, and value moved between
      holders with none created
- [x] A stub carries its convention's share of a year — an ACT/360 stub exactly
      365/360 of an ACT/365F one — while every whole period stays identical
- [x] The blind case named and closed: ACT/ACT ISDA counts a stub inside a
      365-day year exactly as ACT/365F does, so it is seen only on a stub inside
      a leap year, and both facts are tests
- [x] Four breaks, each putting one site back on the default — the rate, the
      accrual, the holding period, the stub — fail 7, 6, 10 and 6 tests
- [ ] The rest of the options keyed on their owning callable, not their
      parameter name alone; twenty-one remain behind that

## Phase 24 — The roadmap is read

Phase 12's first-release item stayed open after `capstack-lbo` 0.1.0 was on the
index, because nothing read the roadmap.

- [x] The release recorded under phase 12, and pinned as recorded, since a
      published version is permanent
- [x] No open item allowed to mention a release, however worded; the two
      items still open are a decision and real work, and are left alone
- [x] The numbering held to no duplicate, no gap and no descent
- [x] Every cross-reference naming a phase that exists and pointing backwards,
      unless it is a note saying where a deferred item was settled — the two
      in phases 9 and 10 are that, on purpose, and a rule demanding strictly
      backward references would have called them slips
- [x] `main`'s roadmap, a resolution note reworded into a plain forward
      reference, and a duplicated phase number, each confirmed to fail first

## Phase 25 — The signature check, seen to see

Phase 22's check that a type in a reachable signature is itself reachable read
resolved hints, and resolving a hint destroys two things it needed. An alias is
expanded before anything can look at it, so the root could drop `Numeric` or
`ScheduleRunner` and the check would pass. And `typing.get_args` returns a
callable's parameters as a plain list that the walk never entered. Neither hid
anything here; both were found where the same probe runs in `abacus`, where the
first was hiding two types.

- [x] The walk enters a callable's parameter list, so a class used only as a
      callback's parameter is seen
- [x] Aliases read from source and compared by identity with what the root
      binds, over every reachable signature and every field of a root class
- [x] The survey asserted non-empty, and the two aliases shown to be spelled in
      real signatures, so the check cannot pass by reading nothing
- [x] The probe's rules tested against source written for each, including that
      `Money = Decimal` is a second name for a class and not an alias
- [x] An alias dropped from the root, a different object bound to its name, a
      private class inside `brent_root`'s callback, and the probe made blind
      again, each confirmed to fail first


## Phase 26 — Supply read off the callable, and the saving off the hold

Phase 20's gate counted an option as chosen if its parameter's *name* was
supplied anywhere, so a default forwarded down the engine and the same name
passed to another callable both read as a caller choosing. Keyed on the owner,
twenty options had only ever run at their defaults. Choosing the eight of the
levered solve found two defects in it.

- [x] Supply resolved per owning callable, by keyword and positionally, each
      positional argument against its own owner's signature — the table was
      keyed on the bare name, so the eleven `of` classmethods shared one
- [x] A forward is a *defaulted* parameter of the enclosing function passed on;
      a local of the same name, or a required parameter, is a choice; a keyword
      reaching a callable through a helper's `**kwargs` is a choice of it
- [x] The rules tested against source written for each, and the outstanding
      set pinned exactly, so it can only shrink
- [x] A period's saving measured against the hold with no interest, not against
      the period from the levered loss pool: at eight turns and a 14% coupon the
      rows reported 116.51 of a saving the cash flow was credited 253.44
- [x] A pool of interest carried into the solve deducted rather than refused by
      the check that the policy agrees with the case
- [x] Every option of the levered solve chosen once, with a value that moves
      the result, and both fixes confirmed to fail first

## Phase 27 — Periods that are not a year

Seven of the options phase 26 found unchosen set a length of time: the five
trailing windows' `months` and an acquired stream's `periods_per_year`. Every
caller asked for twelve months and one period a year, so the code reading them
had run on one value.

- [x] Windows of three, six and twenty-four months on a quarterly grid, each
      checked against the columns it covers rather than against another call;
      a length that is not whole quarters shown never to be complete
- [x] A six-month certification reading both the operating and the debt side
      over the same two quarters, with the balance still read at the test date
- [x] A window of no months refused where it is built: it opened on its own
      closing date, held nothing, and every trailing sum over it was a silent 0
- [x] An acquired stream on a quarterly grid ending each year where the annual
      grid does, and reading each quarter's growth from its own year
- [x] A year of no periods refused by name instead of raising the decimal
      module's division by zero from inside the compounding

## Phase 28 — The last options, and nothing outstanding

The five options phase 26 left after the levered solve and the periods: one
was the gate misreading a result as an offer, one answered a question two ways
and silently preferred one, and three had simply never been chosen.

- [x] A type that only a private builder returns read as a result: `Rate` is
      exported, returned by nothing public, and its `note` is not an offer;
      measured to reclassify that one type and no other
- [x] A contractual profile on a basis other than face, the face's profile
      scaled line by line and still repaying the whole basis
- [x] `undrawn_at` given an index and a period that disagree refused, where it
      used to answer for the period and drop the index without a word
- [x] An add-on that grows at its own rate while the platform's line is
      untouched, and a recapitalisation's label carried to the schedule and to
      the message that refuses one
- [x] The outstanding set empty and deleted, and the gate shown to turn red
      when a choice is removed
