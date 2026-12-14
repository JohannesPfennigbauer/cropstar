import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import update
from sqlalchemy.orm import Session

from cropstar_api.models import ImportBatch, ImportKind, Task
from tests.farm_fixtures import Areas, Farm, Person, create, tasks_url

SLURRY = {
    "kind": "fertiliser",
    "name": "Rindergülle",
    "unit": "m3",
    "value_source": "standard_value",
    "source_reference": "RSD, 8. Auflage",
}


def log_url(farm: Farm, year: int = 2027) -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/crop-log"


def done_on(
    person: Person,
    farm: Farm,
    plot_ids: list[str],
    operation_type: str,
    details: dict[str, Any] | None,
    performed_on: str,
    complete: int | None = None,
) -> Any:
    """A Task with its Operations completed on `performed_on`; only the first `complete`
    of them, if given."""
    task = create(
        person,
        farm,
        title=None,
        operation_type=operation_type,
        plot_ids=plot_ids,
        planned_details=details,
    )
    for operation in task["operations"][:complete]:
        response = person.client.post(
            tasks_url(farm, f"/{task['id']}/operations/{operation['id']}/complete"),
            json={"performed_on": performed_on},
        )
        assert response.status_code == 200, response.text
    return task


def slurry(farm: Farm) -> dict[str, Any]:
    response = farm.admin.client.post(f"/api/farms/{farm.id}/farm-inputs", json=SLURRY)
    assert response.status_code == 201, response.text
    item: dict[str, Any] = response.json()
    return {"type": "fertilisation", "farm_input_id": item["id"], "amount": 15, "unit": "m3_per_ha"}


def mark_imported(db: Session, farm: Farm, task_id: str) -> datetime:
    batch = ImportBatch(
        farm_id=uuid.UUID(farm.id),
        harvest_year=2027,
        kind=ImportKind.FARMDOK_CROP_LOG,
        source_name="Pflanzenbaujournal_2027.xls",
        created_by_id=uuid.UUID(farm.admin.id),
        created_at=datetime(2027, 11, 6, 17, 48, tzinfo=UTC),
    )
    db.add(batch)
    db.flush()
    db.execute(update(Task).where(Task.id == uuid.UUID(task_id)).values(import_batch_id=batch.id))
    db.commit()
    return batch.created_at


def plots(line: dict[str, Any]) -> list[tuple[int, int]]:
    return [(p["field_number"], p["number"]) for p in line["plots"]]


def test_the_log_shows_done_work_of_the_harvest_year_with_its_origin(
    farm: Farm, areas: Areas, db: Session
) -> None:
    manure = slurry(farm)
    recorded = done_on(
        farm.worker, farm, [areas.plot_2027_a], "fertilisation", manure, "2026-10-13"
    )
    imported = done_on(farm.admin, farm, [areas.plot_2027_a], "fertilisation", manure, "2026-10-13")
    imported_at = mark_imported(db, farm, imported["id"])
    disc = {"type": "tillage", "implement": "disc_harrow"}
    partly = done_on(
        farm.worker, farm, [areas.plot_2027_a, areas.plot_2027_b], "tillage", disc, "2027-07-20", 1
    )
    discarded = done_on(farm.worker, farm, [areas.plot_2027_b], "mulching", None, "2027-07-21", 0)
    farm.worker.client.post(tasks_url(farm, f"/{discarded['id']}/discard"))
    done_on(farm.worker, farm, [areas.plot_2026], "tillage", disc, "2026-08-01")

    log = farm.advisor.client.get(log_url(farm)).json()

    manure_line, tillage_line = log["lines"]
    assert (manure_line["performed_on"], plots(manure_line), manure_line["land_use_name"]) == (
        "2026-10-13",
        [(1, 1)],
        "WINTERROGGEN",
    )
    assert (manure_line["farm_input"]["name"], manure_line["amount"], manure_line["unit"]) == (
        "Rindergülle",
        15,
        "m3_per_ha",
    )
    assert manure_line["tasks"] == [
        {"id": recorded["id"], "imported": None},
        {
            "id": imported["id"],
            "imported": {
                "kind": "farmdok_crop_log",
                "imported_at": imported_at.isoformat().replace("+00:00", "Z"),
            },
        },
    ]
    assert (tillage_line["operation_type"], tillage_line["detail"], plots(tillage_line)) == (
        "tillage",
        "disc_harrow",
        [(1, 1)],
    )
    assert tillage_line["tasks"] == [{"id": partly["id"], "imported": None}]
    assert log["incomplete"] == []
    assert log["lock"] is None


def test_incomplete_operations_are_listed(farm: Farm, areas: Areas) -> None:
    sowing = {"type": "sowing", "purpose": "cover_crop"}
    task = done_on(farm.worker, farm, [areas.plot_2027_b], "sowing", sowing, "2027-08-27")

    log = farm.worker.client.get(log_url(farm)).json()

    assert [line["detail"] for line in log["lines"]] == ["cover_crop"]
    assert log["incomplete"] == [
        {
            "operation_id": task["operations"][0]["id"],
            "task_id": task["id"],
            "performed_on": "2027-08-27",
            "plot": {"id": areas.plot_2027_b, "field_number": 1, "number": 2},
            "operation_type": "sowing",
            "missing": ["seed", "rate"],
        }
    ]


def test_only_admins_see_the_farm_identity_in_the_header(farm: Farm, areas: Areas) -> None:
    identity = {
        "ama_farm_number": "1415808",
        "holder_name": "Anna Gruber",
        "street": "Hauptstraße 1",
        "postcode": "2136",
        "town": "Laa an der Thaya",
    }
    farm.admin.client.patch(f"/api/farms/{farm.id}", json=identity)

    admin = farm.admin.client.get(log_url(farm)).json()["header"]
    worker = farm.worker.client.get(log_url(farm)).json()["header"]
    advisor = farm.advisor.client.get(log_url(farm)).json()["header"]

    assert admin == {"farm_name": "Hof Gruber", "identity_visible": True} | identity
    hidden = {"farm_name": "Hof Gruber", "identity_visible": False} | dict.fromkeys(identity)
    assert worker == advisor == hidden


def test_the_log_says_when_the_harvest_year_is_locked(farm: Farm, areas: Areas) -> None:
    farm.admin.client.put(f"/api/farms/{farm.id}/harvest-years/2027/lock")

    lock = farm.worker.client.get(log_url(farm)).json()["lock"]

    assert lock["locked_by"] == {"id": farm.admin.id, "name": farm.admin.name}


def test_the_log_stays_inside_its_farm(farm: Farm, areas: Areas) -> None:
    disc = {"type": "tillage", "implement": "disc_harrow"}
    done_on(farm.worker, farm, [areas.plot_2027_a], "tillage", disc, "2027-07-20")

    stranger = farm.stranger.client.get(log_url(farm))
    own_farm = farm.stranger.client.get("/api/me").json()["memberships"][0]["farm"]["id"]
    own_log = farm.stranger.client.get(f"/api/farms/{own_farm}/harvest-years/2027/crop-log")
    unknown_year = farm.admin.client.get(log_url(farm, 2031))

    assert (stranger.status_code, stranger.json()["detail"]) == (404, "farm_not_found")
    assert own_log.json()["lines"] == []
    assert (unknown_year.status_code, unknown_year.json()["detail"]) == (
        404,
        "harvest_year_not_found",
    )
