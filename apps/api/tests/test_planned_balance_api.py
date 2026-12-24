"""The Planned Balance beside the recorded one."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from cropstar_api.models import Plot
from tests.farm_fixtures import Areas, Farm
from tests.test_crop_log_api import done_on
from tests.test_fertiliser_report_api import (
    ANLAGE5_KG,
    field_url,
    manure,
    peas_before,
    report_url,
    without_irrigation,
)
from tests.test_planning_operations_api import op, send, state


def plan_url(farm: Farm) -> str:
    return f"/api/farms/{farm.id}/harvest-years/2026/planning/fertilisation"


def planned_row(farm: Farm) -> dict[str, Any]:
    response = farm.advisor.client.get(plan_url(farm))
    assert response.status_code == 200, response.text
    (row,) = response.json()["rows"]
    result: dict[str, Any] = row
    return result


def setup(farm: Farm, areas: Areas, db: Session) -> dict[str, Any]:
    peas_before(db, farm)
    without_irrigation(farm)
    farm.admin.client.patch(field_url(farm, areas.field_2026), json={"kg_number": ANLAGE5_KG})
    spreading = manure(farm, 10)
    done_on(farm.worker, farm, [areas.plot_2026], "fertilisation", spreading, "2025-10-13")
    return spreading


def test_open_applications_make_the_planned_balance_differ_and_never_reach_the_report(
    farm: Farm, areas: Areas, db: Session
) -> None:
    spreading = setup(farm, areas, db)
    send(farm.worker, farm, op(areas.plot_2026, state(spreading, "2026-03-02")), year=2026)
    farm.admin.client.patch(
        f"/api/farms/{farm.id}/plots/{areas.plot_2026}/fertilisation",
        json={"expected_yield_t_per_ha": 2.5},
    )

    row = planned_row(farm)

    recorded, planned = row["recorded"], row["planned"]
    assert (recorded["applied"]["value"], planned["applied"]["value"]) == (22.75, 45.5)
    difference = planned["balance_per_ha"]["value"] - recorded["balance_per_ha"]["value"]
    assert difference == 22.75
    assert recorded["removal"]["value"] == planned["removal"]["value"] == 65
    assert (row["assumption"]["yield_basis"], row["assumption"]["yield_t_per_ha"]) == ("plot", 2.5)
    (report,) = farm.advisor.client.get(report_url(farm)).json()["rows"]
    assert (report["applied"]["value"], report["removal"]["value"]) == (22.75, None)


def test_earlier_reasons_and_cap_sources_are_offered_again(
    farm: Farm, areas: Areas, db: Session
) -> None:
    setup(farm, areas, db)
    farm.admin.client.patch(
        f"/api/farms/{farm.id}/plots/{areas.plot_2026}/fertilisation",
        json={"yield_level_reason": "Trockenjahr", "cap_source": "LK Düngeempfehlung"},
    )

    body = farm.advisor.client.get(plan_url(farm)).json()

    assert body["yield_level_reasons"] == ["Trockenjahr"]
    assert body["cap_sources"] == ["LK Düngeempfehlung"]


def test_the_expected_yield_comes_from_the_farm_average_else_from_level_medium(
    farm: Farm, areas: Areas, db: Session
) -> None:
    setup(farm, areas, db)

    without_history = planned_row(farm)["assumption"]

    assert without_history["yield_basis"] == "medium_level"
    low, high = without_history["medium_band"]["low"], without_history["medium_band"]["high"]
    assert without_history["yield_t_per_ha"] == (low + high) / 2
    assert planned_row(farm)["planned"]["balance_per_ha"]["value"] is not None

    # The same crop the year before: its recorded harvest stands for this year's.
    earlier = db.query(Plot).filter_by(land_use_code="201").one()
    earlier.land_use_code, earlier.land_use_name = "307", "SONNENBLUMEN"
    db.commit()
    harvest = {"type": "harvest", "product": "grain", "yield_t_per_ha": 3}
    done_on(farm.worker, farm, [str(uuid.UUID(str(earlier.id)))], "harvest", harvest, "2025-09-20")

    assumption = planned_row(farm)["assumption"]

    assert (assumption["yield_basis"], assumption["yield_t_per_ha"]) == ("farm_average", 3)
    assert assumption["average"] == {"first_year": 2025, "last_year": 2025, "plots": 1}
