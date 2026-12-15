"""Reader for farmdok's field balance (_Schlagbezogene Bilanzierung_), a legacy `.xls` report.

Title "Schlagbezogene Bilanzierung …", the Harvest Year under "Erntejahr", two header rows and
one row per Field and crop: Field number and name, hectares, crop, planned N, yield, moisture,
crude protein, N removal per t, carry-over, predecessor credit, applied N, supply, removal and
balance per ha, then supply, removal and balance per Plot. farmdok lists no Plot number, so a
row is found by Field number and area.

Pure: file content in, a `BalanceReport` out, or `FarmdokError`.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from cropstar_api.farmdok.report import (
    FarmdokError,
    Problem,
    ProblemCode,
    below,
    hectares,
    open_sheet,
    same,
    text,
    whole,
)

_TITLE = "Schlagbezogene Bilanzierung"
# Columns after Field number, name, hectares and crop, in the order farmdok prints them.
_FIGURES = (
    "planned_n",
    "yield_t",
    "moisture",
    "protein",
    "removal_factor",
    "carry",
    "credit",
    "applied",
    "supply",
    "removal",
    "balance",
    "supply_plot",
    "removal_plot",
    "balance_plot",
)


@dataclass(frozen=True)
class BalanceRow:
    # Spreadsheet row, counted from 1.
    line: int
    field_number: int
    field_name: str | None
    area_ha: Decimal
    crop: str
    # kg N per ha (per t for the removal factor, per Plot for the last three); farmdok prints
    # 0 for anything it does not know.
    figures: dict[str, Decimal]


@dataclass(frozen=True)
class BalanceReport:
    harvest_year: int
    rows: tuple[BalanceRow, ...]


def read_balance_report(content: bytes) -> BalanceReport:
    cells = open_sheet(content)
    if not cells or not any(isinstance(v, str) and v.strip().startswith(_TITLE) for v in cells[0]):
        raise FarmdokError([Problem(ProblemCode.NOT_A_BALANCE_REPORT)])
    year = whole(below(cells, "Erntejahr"))
    header = next((r for r, row in enumerate(cells[:20]) if row and same(row[0], "FS")), None)
    if year is None or header is None:
        raise FarmdokError([Problem(ProblemCode.NOT_A_BALANCE_REPORT)])
    rows = []
    problems = []
    for r in range(header + 2, len(cells)):
        values = cells[r]
        field = whole(values[0]) if values else None
        if field is None:
            continue
        try:
            area = hectares(values[2])
            figures = {name: _number(values[4 + i]) for i, name in enumerate(_FIGURES)}
        except (ValueError, IndexError):
            problems.append(Problem(ProblemCode.INVALID_ROW, row=r + 1))
            continue
        if area is None:
            problems.append(Problem(ProblemCode.INVALID_ROW, row=r + 1))
            continue
        rows.append(
            BalanceRow(r + 1, field, text(values[1]) or None, area, text(values[3]), figures)
        )
    if problems:
        raise FarmdokError(problems)
    if not rows:
        raise FarmdokError([Problem(ProblemCode.EMPTY)])
    return BalanceReport(year, tuple(rows))


def _number(value: Any) -> Decimal:
    if value is None or value == "":
        return Decimal(0)
    if isinstance(value, float):
        return Decimal(repr(value))
    return Decimal(str(value).replace(",", ".").strip())
