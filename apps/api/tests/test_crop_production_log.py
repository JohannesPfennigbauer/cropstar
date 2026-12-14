import uuid
from datetime import UTC, date, datetime

from cropstar_api.crop_production_log import (
    DoneOperation,
    FarmInputRef,
    Missing,
    PlotRef,
    TaskRef,
    build,
)
from cropstar_api.operation_details import (
    FertilisationDetails,
    FertilisationUnit,
    HarvestDetails,
    HarvestedProduct,
    OperationDetails,
    SowingDetails,
    SowingPurpose,
    SowingUnit,
    TillageDetails,
    TillageImplement,
)

WHEAT = ("138", "WINTERWEICHWEIZEN")
BARLEY = ("111", "SOMMERBRAUGERSTE")
MANURE = FarmInputRef(uuid.uuid4(), "Rindermist")
COMPOST = FarmInputRef(uuid.uuid4(), "Kompost")
SEED = FarmInputRef(uuid.uuid4(), "Winterweizen Z-Saatgut")
PLOTS = {
    (field, number): PlotRef(uuid.uuid4(), field, number)
    for field in (1, 2, 3, 20, 21)
    for number in (1, 2)
}
OCT_13 = date(2025, 10, 13)
OCT_17 = date(2025, 10, 17)
TASK = TaskRef(uuid.uuid4())
OTHER_TASK = TaskRef(uuid.uuid4(), "farmdok_crop_log", datetime(2026, 11, 6, tzinfo=UTC))


def done(
    plot: tuple[int, int],
    operation_type: str,
    details: OperationDetails | None,
    *,
    on: date | None = OCT_13,
    crop: tuple[str, str] = WHEAT,
    farm_input: FarmInputRef | None = None,
    task: TaskRef = TASK,
) -> DoneOperation:
    return DoneOperation(
        id=uuid.uuid4(),
        task=task,
        plot=PLOTS[plot],
        land_use_code=crop[0],
        land_use_name=crop[1],
        operation_type=operation_type,
        performed_on=on,
        actual_details=details,
        farm_input=farm_input,
    )


def manure(
    plot: tuple[int, int],
    amount: float = 15,
    *,
    on: date = OCT_13,
    crop: tuple[str, str] = WHEAT,
    task: TaskRef = TASK,
) -> DoneOperation:
    details = FertilisationDetails(
        farm_input_id=MANURE.id, amount=amount, unit=FertilisationUnit.M3_PER_HA
    )
    return done(plot, "fertilisation", details, on=on, crop=crop, farm_input=MANURE, task=task)


def disc(plot: tuple[int, int], *, on: date = OCT_13) -> DoneOperation:
    return done(plot, "tillage", TillageDetails(implement=TillageImplement.DISC_HARROW), on=on)


def test_equal_work_on_several_plots_is_one_line() -> None:
    log = build([manure((21, 1)), manure((20, 1)), manure((20, 2))])

    [line] = log.lines
    assert [(p.field_number, p.number) for p in line.plots] == [(20, 1), (20, 2), (21, 1)]
    assert (line.operation_type, line.farm_input, line.amount, line.unit) == (
        "fertilisation",
        MANURE,
        15,
        "m3_per_ha",
    )
    assert line.land_use_name == "WINTERWEICHWEIZEN"
    assert line.tasks == (TASK,)


def test_equal_work_from_several_tasks_is_one_line_with_both_tasks() -> None:
    log = build([manure((20, 1)), manure((21, 1), task=OTHER_TASK)])

    [line] = log.lines
    assert line.tasks == (TASK, OTHER_TASK)


def test_any_difference_splits_the_line() -> None:
    log = build(
        [
            manure((1, 1)),
            manure((2, 1), amount=14.96),
            manure((3, 1), on=OCT_17),
            manure((20, 1), crop=BARLEY),
            done(
                (21, 1),
                "fertilisation",
                FertilisationDetails(
                    farm_input_id=COMPOST.id, amount=15, unit=FertilisationUnit.M3_PER_HA
                ),
                farm_input=COMPOST,
            ),
            done(
                (1, 2),
                "fertilisation",
                FertilisationDetails(
                    farm_input_id=MANURE.id, amount=15, unit=FertilisationUnit.T_PER_HA
                ),
                farm_input=MANURE,
            ),
        ]
    )

    assert len(log.lines) == 6


def test_one_task_with_different_amounts_per_plot_gives_a_line_each() -> None:
    log = build([manure((20, 1), amount=15), manure((21, 1), amount=12)])

    assert sorted(line.amount or 0 for line in log.lines) == [12, 15]
    assert all(line.tasks == (TASK,) for line in log.lines)


def test_tillage_has_its_implement_and_no_product_or_amount() -> None:
    [line] = build([disc((20, 1))]).lines

    assert (line.detail, line.farm_input, line.amount, line.unit) == (
        "disc_harrow",
        None,
        None,
        None,
    )


def test_harvest_shows_product_and_yield_in_tonnes() -> None:
    details = HarvestDetails(
        product=HarvestedProduct.GRAIN, yield_t_per_ha=3.4599, crude_protein_percent=11
    )

    [line] = build([done((20, 1), "harvest", details)]).lines

    assert (line.detail, line.amount, line.unit) == ("grain", 3.4599, "t_per_ha")
    assert build([done((20, 1), "harvest", details)]).incomplete == ()


def test_sowing_carries_purpose_seed_and_rate() -> None:
    details = SowingDetails(
        purpose=SowingPurpose.MAIN_CROP,
        farm_input_id=SEED.id,
        rate=170,
        unit=SowingUnit.KG_PER_HA,
    )

    [line] = build([done((20, 1), "sowing", details, farm_input=SEED)]).lines

    assert (line.detail, line.farm_input, line.amount, line.unit) == (
        "main_crop",
        SEED,
        170,
        "kg_per_ha",
    )


def test_lines_run_by_date_then_working_order_then_plot() -> None:
    harvest = HarvestDetails(yield_t_per_ha=3.5)
    log = build(
        [
            disc((1, 1), on=OCT_17),
            disc((2, 1)),
            done((3, 1), "harvest", harvest),
            manure((1, 1)),
            disc((1, 1)),
        ]
    )

    assert [(line.performed_on, line.operation_type) for line in log.lines] == [
        (OCT_13, "harvest"),
        (OCT_13, "fertilisation"),
        (OCT_13, "tillage"),
        (OCT_17, "tillage"),
    ]
    tillage = log.lines[2]
    assert [p.field_number for p in tillage.plots] == [1, 2]


def test_incomplete_operations_are_listed_and_still_in_the_log() -> None:
    sowing = done((20, 1), "sowing", SowingDetails(purpose=SowingPurpose.COVER_CROP))
    fertilisation = done((21, 1), "fertilisation", None)
    harvest = done((1, 1), "harvest", HarvestDetails(product=HarvestedProduct.GRAIN), on=None)

    log = build([sowing, fertilisation, harvest])

    assert [(i.operation, i.missing) for i in log.incomplete] == [
        (sowing, (Missing.SEED, Missing.RATE)),
        (fertilisation, (Missing.FERTILISER, Missing.AMOUNT)),
        (harvest, (Missing.DATE, Missing.YIELD)),
    ]
    assert len(log.lines) == 3
    assert log.lines[-1].performed_on is None


def test_tillage_without_details_is_complete() -> None:
    log = build([done((20, 1), "tillage", None)])

    assert log.incomplete == ()
    assert log.lines[0].detail is None
