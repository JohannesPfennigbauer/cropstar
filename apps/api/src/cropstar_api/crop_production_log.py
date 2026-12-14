"""The crop production log (_Pflanzenbaujournal_) of one Harvest Year, from its Done Operations.

A line is what was done on one day to Plots of one Land Use, in the same way: Operation Type,
the telling detail (implement, mulched material, sowing purpose or harvested product), Farm
Input, amount and unit. Equal Operations share a line across Plots and across Tasks; any
difference splits them. Lines run by date, within a day in the order work usually follows,
then by first Plot. Operations missing what the log needs are listed as incomplete and still
make a line with what is known.

Pure: Done Operations in, lines and incomplete Operations out. Which Operations count (Done,
of this Harvest Year, of this Farm) is the caller's choice.
"""

import enum
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

from cropstar_api.operation_details import (
    FertilisationDetails,
    HarvestDetails,
    MechanicalWeedControlDetails,
    MulchingDetails,
    OperationDetails,
    SowingDetails,
    TillageDetails,
)


class LogUnit(enum.StrEnum):
    """Every amount in the log is per hectare."""

    KG_PER_HA = "kg_per_ha"
    T_PER_HA = "t_per_ha"
    M3_PER_HA = "m3_per_ha"
    L_PER_HA = "l_per_ha"
    SEEDS_PER_M2 = "seeds_per_m2"
    SEEDS_PER_HA = "seeds_per_ha"


class Missing(enum.StrEnum):
    DATE = "date"
    SEED = "seed"
    RATE = "rate"
    FERTILISER = "fertiliser"
    AMOUNT = "amount"
    YIELD = "yield"


# Within one day: harvest, then clearing and spreading, then working the soil, sowing last.
_DAY_ORDER = (
    "harvest",
    "mulching",
    "fertilisation",
    "tillage",
    "sowing",
    "mechanical_weed_control",
)


@dataclass(frozen=True)
class PlotRef:
    id: uuid.UUID
    field_number: int
    number: int


@dataclass(frozen=True)
class TaskRef:
    id: uuid.UUID
    # Set for Tasks an import created: what was imported, and when.
    imported_kind: str | None = None
    imported_at: datetime | None = None


@dataclass(frozen=True)
class FarmInputRef:
    id: uuid.UUID
    name: str


@dataclass(frozen=True)
class DoneOperation:
    id: uuid.UUID
    task: TaskRef
    plot: PlotRef
    land_use_code: str
    land_use_name: str
    operation_type: str
    performed_on: date | None
    actual_details: OperationDetails | None
    # The seed or fertiliser the Actual Details refer to.
    farm_input: FarmInputRef | None = None


@dataclass(frozen=True)
class LogLine:
    performed_on: date | None
    plots: tuple[PlotRef, ...]
    land_use_code: str
    land_use_name: str
    operation_type: str
    detail: str | None
    farm_input: FarmInputRef | None
    amount: float | None
    unit: LogUnit | None
    tasks: tuple[TaskRef, ...]


@dataclass(frozen=True)
class IncompleteOperation:
    operation: DoneOperation
    missing: tuple[Missing, ...]


@dataclass(frozen=True)
class CropProductionLog:
    lines: tuple[LogLine, ...]
    incomplete: tuple[IncompleteOperation, ...]


def build(operations: Iterable[DoneOperation]) -> CropProductionLog:
    groups: dict[tuple[object, ...], list[DoneOperation]] = {}
    incomplete = []
    for operation in operations:
        missing = _missing(operation)
        if missing:
            incomplete.append(IncompleteOperation(operation, missing))
        groups.setdefault(_key(operation), []).append(operation)
    lines = sorted((_line(group) for group in groups.values()), key=_order)
    return CropProductionLog(
        lines=tuple(lines),
        incomplete=tuple(
            sorted(incomplete, key=lambda i: (_day(i.operation.performed_on), _plot(i.operation)))
        ),
    )


def _key(operation: DoneOperation) -> tuple[object, ...]:
    amount, unit = _amount(operation.actual_details)
    return (
        operation.performed_on,
        operation.land_use_code,
        operation.land_use_name,
        operation.operation_type,
        _detail(operation.actual_details),
        operation.farm_input.id if operation.farm_input else None,
        amount,
        unit,
    )


def _line(group: list[DoneOperation]) -> LogLine:
    first = group[0]
    amount, unit = _amount(first.actual_details)
    return LogLine(
        performed_on=first.performed_on,
        plots=tuple(sorted({o.plot for o in group}, key=lambda p: (p.field_number, p.number))),
        land_use_code=first.land_use_code,
        land_use_name=first.land_use_name,
        operation_type=first.operation_type,
        detail=_detail(first.actual_details),
        farm_input=first.farm_input,
        amount=amount,
        unit=unit,
        tasks=tuple(dict.fromkeys(o.task for o in group)),
    )


def _order(line: LogLine) -> tuple[object, ...]:
    kind = line.operation_type
    position = _DAY_ORDER.index(kind) if kind in _DAY_ORDER else len(_DAY_ORDER)
    first = line.plots[0]
    return (_day(line.performed_on), position, first.field_number, first.number, line.detail or "")


def _day(performed_on: date | None) -> date:
    return performed_on or date.max


def _plot(operation: DoneOperation) -> tuple[int, int]:
    return (operation.plot.field_number, operation.plot.number)


def _detail(details: OperationDetails | None) -> str | None:
    match details:
        case TillageDetails() | MechanicalWeedControlDetails():
            return details.implement.value if details.implement else None
        case MulchingDetails():
            return details.material.value if details.material else None
        case SowingDetails():
            return details.purpose.value if details.purpose else None
        case HarvestDetails():
            return details.product.value if details.product else None
    return None


def _amount(details: OperationDetails | None) -> tuple[float | None, LogUnit | None]:
    match details:
        case SowingDetails():
            return details.rate, LogUnit(details.unit) if details.unit else None
        case FertilisationDetails():
            return details.amount, LogUnit(details.unit) if details.unit else None
        case HarvestDetails() if details.yield_t_per_ha is not None:
            return details.yield_t_per_ha, LogUnit.T_PER_HA
    return None, None


def _missing(operation: DoneOperation) -> tuple[Missing, ...]:
    missing = [] if operation.performed_on else [Missing.DATE]
    amount, _ = _amount(operation.actual_details)
    match operation.operation_type:
        case "sowing":
            missing += [] if operation.farm_input else [Missing.SEED]
            missing += [] if amount is not None else [Missing.RATE]
        case "fertilisation":
            missing += [] if operation.farm_input else [Missing.FERTILISER]
            missing += [] if amount is not None else [Missing.AMOUNT]
        case "harvest":
            missing += [] if amount is not None else [Missing.YIELD]
    return tuple(missing)
