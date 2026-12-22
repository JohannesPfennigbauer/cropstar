import uuid
from typing import Any

from sqlalchemy.orm import Session

from cropstar_api.models import Plot
from tests.farm_fixtures import Areas, Farm, Person, tasks_url

KW14 = "2027-04-05"
KW16 = "2027-04-19"
TINE = {"type": "mechanical_weed_control", "implement": "tine_weeder"}
HOE = {"type": "mechanical_weed_control", "implement": "hoe"}


def url(farm: Farm, year: int = 2027) -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/planning/operations"


def state(details: dict[str, Any] = TINE, week: str | None = KW14, **extra: Any) -> dict[str, Any]:
    return {
        "operation_type": details["type"],
        "planned_week": week,
        "planned_details": details,
        **extra,
    }


def op(plot: str, to: dict[str, Any] | None, operation_id: str | None = None) -> dict[str, Any]:
    return {"operation_id": operation_id or str(uuid.uuid4()), "plot_id": plot, "state": to}


def send(person: Person, farm: Farm, *edits: dict[str, Any], year: int = 2027) -> Any:
    return person.client.post(url(farm, year), json={"edits": list(edits)})


def planned(farm: Farm) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = farm.advisor.client.get(url(farm)).json()["operations"]
    return operations


def suggested(farm: Farm, plot: str) -> list[dict[str, Any]]:
    listed: list[dict[str, Any]] = farm.advisor.client.get(url(farm)).json()["suggestions"]
    return [s for s in listed if s["plot_id"] == plot]


def tasks(farm: Farm) -> list[dict[str, Any]]:
    listed: list[dict[str, Any]] = farm.admin.client.get(tasks_url(farm)).json()
    return listed


def test_equal_entries_share_a_task_and_a_changed_one_splits_off_keeping_its_board_place(
    farm: Farm, areas: Areas
) -> None:
    first, second = op(areas.plot_2027_a, state()), op(areas.plot_2027_b, state())

    response = send(farm.worker, farm, first, second)

    assert response.status_code == 200, response.text
    [task] = tasks(farm)
    assert (task["planned_week"], task["due_date"], len(task["operations"])) == (KW14, None, 2)
    farm.admin.client.patch(
        tasks_url(farm, f"/{task['id']}"), json={"priority": "high", "title": "Striegeln"}
    )

    send(farm.worker, farm, op(areas.plot_2027_b, state(week=KW16), second["operation_id"]))

    by_week = {t["planned_week"]: t for t in tasks(farm)}
    assert [o["plot"]["id"] for o in by_week[KW14]["operations"]] == [areas.plot_2027_a]
    assert by_week[KW16]["priority"] == "high"

    # Back to the same plan, it joins the first Task again; the emptied one goes.
    send(farm.worker, farm, op(areas.plot_2027_b, state(), second["operation_id"]))

    [joined] = tasks(farm)
    assert (joined["id"], joined["title"], len(joined["operations"])) == (
        task["id"],
        "Striegeln",
        2,
    )


def test_changing_every_operation_of_a_task_alike_keeps_the_task(farm: Farm, areas: Areas) -> None:
    edits = [op(areas.plot_2027_a, state()), op(areas.plot_2027_b, state())]
    send(farm.admin, farm, *edits)
    [before] = tasks(farm)

    send(farm.admin, farm, *[{**e, "state": state(HOE, KW16)} for e in edits])

    [after] = tasks(farm)
    assert (after["id"], after["planned_week"]) == (before["id"], KW16)
    assert [o["planned_details"]["implement"] for o in after["operations"]] == ["hoe", "hoe"]


def test_two_equal_operations_on_one_plot_get_a_task_each(farm: Farm, areas: Areas) -> None:
    send(farm.admin, farm, op(areas.plot_2027_a, state()), op(areas.plot_2027_a, state()))

    assert [len(t["operations"]) for t in tasks(farm)] == [1, 1]


def test_ticking_records_the_plan_as_done_and_unticking_reopens(farm: Farm, areas: Areas) -> None:
    edit = op(areas.plot_2027_a, state())
    send(farm.admin, farm, edit)

    send(
        farm.worker,
        farm,
        {**edit, "state": state(done=True, performed_on="2027-04-07")},
    )

    [operation] = planned(farm)
    assert (operation["done"], operation["performed_on"]) == (True, "2027-04-07")
    assert operation["actual_details"]["implement"] == "tine_weeder"
    assert tasks(farm)[0]["status"] == "done"
    log = farm.admin.client.get(f"/api/farms/{farm.id}/plots/{areas.plot_2027_a}/operations").json()
    assert [entry["performed_on"] for entry in log] == ["2027-04-07"]

    send(farm.worker, farm, edit)

    assert (planned(farm)[0]["done"], tasks(farm)[0]["status"]) == (False, "open")


def test_done_operations_are_neither_changed_nor_removed_and_a_batch_is_all_or_nothing(
    farm: Farm, areas: Areas
) -> None:
    edit = op(areas.plot_2027_a, state(done=True))
    send(farm.admin, farm, edit)
    new = op(areas.plot_2027_b, state())

    changed = send(farm.admin, farm, new, {**edit, "state": state(week=KW16, done=True)})
    removed = send(farm.admin, farm, new, {**edit, "state": None})

    assert (changed.status_code, changed.json()["detail"]) == (409, "operation_done")
    assert (removed.status_code, removed.json()["detail"]) == (409, "operation_done")
    assert len(planned(farm)) == 1


def test_removing_the_last_operation_removes_its_task(farm: Farm, areas: Areas) -> None:
    edit = op(areas.plot_2027_a, state())
    send(farm.admin, farm, edit)

    send(farm.admin, farm, {**edit, "state": None})

    assert (planned(farm), tasks(farm)) == ([], [])


def test_advisors_and_locked_years_cannot_plan(farm: Farm, areas: Areas) -> None:
    edit = op(areas.plot_2027_a, state())

    advisor = send(farm.advisor, farm, edit)
    farm.admin.client.put(f"/api/farms/{farm.id}/harvest-years/2027/lock")
    locked = send(farm.admin, farm, edit)

    assert (advisor.status_code, advisor.json()["detail"]) == (403, "forbidden_for_role")
    assert (locked.status_code, locked.json()["detail"]) == (409, "harvest_year_locked")
    assert planned(farm) == []


def test_the_last_season_of_the_crop_is_suggested_until_it_is_planned(
    farm: Farm, areas: Areas, db: Session
) -> None:
    plot = db.get(Plot, uuid.UUID(areas.plot_2027_a))
    assert plot is not None
    plot.land_use_code = "307"
    db.commit()
    sowing = state(
        {"type": "sowing", "purpose": "main_crop"},
        "2026-04-13",
        done=True,
        performed_on="2026-04-15",
    )
    send(farm.admin, farm, op(areas.plot_2026, sowing), year=2026)

    [suggestion] = suggested(farm, areas.plot_2027_a)

    assert suggestion["planned_week"] == KW16
    assert suggestion["origin"] == {"kind": "history", "harvest_year": 2026, "plot": "1.1"}
    # The fallow Plot has no past season: its Base Sequence, with sources.
    [mulching] = suggested(farm, areas.plot_2027_b)
    assert (mulching["operation_type"], mulching["origin"]["kind"]) == ("mulching", "base_sequence")
    assert mulching["origin"]["sources"]
    taken = state(suggestion["planned_details"], suggestion["planned_week"])
    send(farm.admin, farm, op(areas.plot_2027_a, taken))
    assert suggested(farm, areas.plot_2027_a) == []


def test_a_plot_of_another_year_is_refused(farm: Farm, areas: Areas) -> None:
    response = send(farm.admin, farm, op(areas.plot_2026, state()))

    assert response.status_code == 422, response.text


def test_the_planned_week_follows_a_due_date_and_a_new_week_drops_it(farm: Farm) -> None:
    task = farm.admin.client.post(
        tasks_url(farm), json={"title": "Zaun", "due_date": "2027-04-08"}
    ).json()
    assert task["planned_week"] == KW14

    moved = farm.admin.client.patch(
        tasks_url(farm, f"/{task['id']}"), json={"planned_week": "2027-04-21"}
    ).json()
    outside = farm.admin.client.patch(
        tasks_url(farm, f"/{task['id']}"),
        json={"planned_week": KW14, "due_date": "2027-04-20"},
    )

    assert (moved["planned_week"], moved["due_date"]) == (KW16, None)
    assert (outside.status_code, outside.json()["detail"]) == (422, "due_date_outside_week")
