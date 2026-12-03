"""Windows that are not twelve months long.

Every trailing figure here -- earnings, revenue, a covenant's certification --
takes a ``months`` and every caller asked for twelve. That made the window's
length a claim nobody had checked: the code reading it ran on one value. These
tests choose the other lengths a credit agreement or an analyst actually asks
for, on a quarterly grid where the length decides how many columns go in, and
check each against the columns themselves rather than against another call of
the function being tested.
"""

from __future__ import annotations

from datetime import date

import pytest

from capstack.covenants import Certification
from capstack.daycount import DayCount
from capstack.debt import CapitalStructure, DebtSchedule, Tranche, TrancheKind
from capstack.drivers import Driver
from capstack.money import ZERO, Money
from capstack.operating import OperatingAssumptions, OperatingModel
from capstack.periods import Frequency, PeriodGrid, trailing_window

CLOSE = date(2026, 6, 30)
YEARS = 3


def quarterly() -> OperatingModel:
    assumptions = OperatingAssumptions.of(
        revenue_growth=Driver.of(["0.09", "0.07", "0.05"]),
        ebitda_margin=Driver.of(["0.20", "0.21", "0.22"]),
        da_rate=Driver.constant("0.03", YEARS),
        capex_rate=Driver.constant("0.04", YEARS),
        nwc_rate=Driver.constant("0.15", YEARS),
        tax_rate="0.25",
    )
    grid = PeriodGrid.build(CLOSE, YEARS, Frequency.QUARTERLY)
    return OperatingModel.project(grid, assumptions, opening_revenue=1000)


def last(model: OperatingModel, position: int, columns: int, field: str) -> Money:
    """The sum of ``columns`` consecutive quarters ending at ``position``."""
    rows = list(model)[position - columns + 1 : position + 1]
    assert len(rows) == columns
    return sum((getattr(row, field) for row in rows), ZERO)


# What fits, and when it is complete. Measured on a three-year quarterly grid:
# a window is complete once enough quarters lie behind it, and a length that is
# not a whole number of quarters holds the quarters wholly inside it and is
# never complete -- four months holds one quarter and is a third of a month
# short of anything a lender would certify.
LENGTHS = [
    (3, 1, 0),
    (6, 2, 1),
    (12, 4, 3),
    (24, 8, 7),
]


@pytest.mark.parametrize(("months", "columns", "first_complete"), LENGTHS)
def test_a_window_holds_the_quarters_its_length_covers(
    months: int, columns: int, first_complete: int
) -> None:
    periods = list(PeriodGrid.build(CLOSE, YEARS, Frequency.QUARTERLY))
    for position in range(len(periods)):
        window = trailing_window(periods, position, months)
        assert len(window.periods) == min(columns, position + 1)
        assert window.complete is (position >= first_complete)
        assert window.periods[-1] == periods[position]


def test_a_length_that_is_not_whole_quarters_is_never_complete() -> None:
    periods = list(PeriodGrid.build(CLOSE, YEARS, Frequency.QUARTERLY))
    for position in range(len(periods)):
        window = trailing_window(periods, position, months=4)
        assert len(window.periods) == 1
        assert not window.complete


@pytest.mark.parametrize("months", [0, -6])
def test_a_window_of_no_months_is_refused(months: int) -> None:
    periods = list(PeriodGrid.build(CLOSE, YEARS, Frequency.QUARTERLY))
    with pytest.raises(ValueError, match="at least one month"):
        trailing_window(periods, 4, months)


@pytest.mark.parametrize(("months", "columns", "_"), LENGTHS)
def test_trailing_earnings_and_revenue_sum_the_columns_the_length_covers(
    months: int, columns: int, _: int
) -> None:
    model = quarterly()
    position = 9
    assert model.window(position, months=months).complete
    assert len(model.window(position, months=months).periods) == columns
    assert model.trailing_ebitda(position, months=months) == last(
        model, position, columns, "ebitda"
    )
    assert model.trailing_revenue(position, months=months) == last(
        model, position, columns, "revenue"
    )


def test_two_years_are_two_consecutive_years() -> None:
    model = quarterly()
    for position in range(7, len(model)):
        assert model.trailing_ebitda(position, months=24) == model.trailing_ebitda(
            position
        ) + model.trailing_ebitda(position - 4)


def test_the_model_refuses_a_window_of_no_months() -> None:
    model = quarterly()
    for ask in (model.window, model.trailing_ebitda, model.trailing_revenue):
        with pytest.raises(ValueError, match="at least one month"):
            ask(5, months=0)


def test_a_certification_over_six_months_reads_six_months_of_both_sides() -> None:
    model = quarterly()
    structure = CapitalStructure.of(
        [Tranche.of("Notes", TrancheKind.NOTES, 800, cash_rate="0.07", floating=False)],
        day_count=DayCount.ACT_360,
    )
    rows = DebtSchedule.from_operating_model(structure, model, opening_cash=400)
    position = 6
    year = Certification.assemble(position, rows, model)
    half = Certification.assemble(position, rows, model, months=6)

    assert len(half.window.periods) == 2
    assert half.window.complete
    assert half.ebitda == last(model, position, 2, "ebitda")
    assert half.capital_expenditure == last(model, position, 2, "capital_expenditure")
    debt = list(rows)[position - 1 : position + 1]
    assert half.cash_cost_of_debt == sum((r.cash_cost_of_debt for r in debt), ZERO)
    # The balance is a stock and is read at the test date whatever the window.
    assert half.debt == year.debt
    assert ZERO < half.ebitda < year.ebitda

    with pytest.raises(ValueError, match="at least one month"):
        Certification.assemble(position, rows, model, months=0)
