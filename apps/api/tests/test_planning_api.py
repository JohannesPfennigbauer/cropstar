from typing import Any

from tests.farm_fixtures import Areas, Farm, Person

WHEAT_SEED = {
    "kind": "seed",
    "name": "Winterweizen Z-Saatgut",
    "land_use_code": "138",
    "variety": "Capo",
}
RYE_SEED = {"kind": "seed", "name": "Hofeigener Roggen", "land_use_code": "142"}


def plan_url(farm: Farm, year: int, suffix: str = "/crop-plan") -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/planning{suffix}"


def edit(person: Person, farm: Farm, year: int, *edits: dict[str, Any]) -> Any:
    return person.client.post(
        plan_url(farm, year, "/edits"), json={"edits": [{"kind": "crop_plan", **e} for e in edits]}
    )


def seed(farm: Farm, body: dict[str, Any]) -> str:
    response = farm.admin.client.post(f"/api/farms/{farm.id}/farm-inputs", json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def entries(farm: Farm, year: int) -> list[tuple[str, int, str, str | None]]:
    plan = farm.advisor.client.get(plan_url(farm, year)).json()
    return [
        (e["plot_id"], e["harvest_year"], e["land_use_code"], e["seed"] and e["seed"]["variety"])
        for e in plan["entries"]
    ]


def test_a_worker_plans_the_next_years_in_one_batch_and_clears_a_year_again(
    farm: Farm, areas: Areas
) -> None:
    wheat = seed(farm, WHEAT_SEED)
    plot = areas.plot_2026

    planned = edit(
        farm.worker,
        farm,
        2026,
        {"plot_id": plot, "harvest_year": 2027, "land_use_code": "138", "seed_id": wheat},
        {"plot_id": plot, "harvest_year": 2028, "land_use_code": "142"},
        {"plot_id": plot, "harvest_year": 2029, "land_use_code": "155"},
    )
    cleared = edit(
        farm.worker, farm, 2026, {"plot_id": plot, "harvest_year": 2028, "land_use_code": None}
    )

    assert planned.status_code == 200, planned.text
    assert planned.json()["years"] == [2027, 2028, 2029]
    assert cleared.status_code == 200, cleared.text
    assert entries(farm, 2026) == [(plot, 2027, "138", "Capo"), (plot, 2029, "155", None)]
    assert cleared.json()["entries"][0]["land_use_name"]


def test_the_plan_stays_with_the_year_it_was_made_in(farm: Farm, areas: Areas) -> None:
    edit(
        farm.admin,
        farm,
        2026,
        {"plot_id": areas.plot_2026, "harvest_year": 2028, "land_use_code": "142"},
    )
    edit(
        farm.admin,
        farm,
        2027,
        {"plot_id": areas.plot_2027_a, "harvest_year": 2028, "land_use_code": "155"},
    )

    assert entries(farm, 2026) == [(areas.plot_2026, 2028, "142", None)]
    assert entries(farm, 2027) == [(areas.plot_2027_a, 2028, "155", None)]


def test_advisors_read_the_plan_but_only_admins_and_workers_change_it(
    farm: Farm, areas: Areas
) -> None:
    change = {"plot_id": areas.plot_2026, "harvest_year": 2027, "land_use_code": "142"}

    advisor = edit(farm.advisor, farm, 2026, change)
    stranger = edit(farm.stranger, farm, 2026, change)
    read = farm.advisor.client.get(plan_url(farm, 2026))

    assert (advisor.status_code, advisor.json()["detail"]) == (403, "forbidden_for_role")
    assert stranger.status_code in (403, 404)
    assert read.status_code == 200
    assert read.json()["can_edit"] is False
    assert entries(farm, 2026) == []


def test_a_locked_harvest_year_freezes_its_plan(farm: Farm, areas: Areas) -> None:
    farm.admin.client.put(f"/api/farms/{farm.id}/harvest-years/2026/lock")

    locked = edit(
        farm.admin,
        farm,
        2026,
        {"plot_id": areas.plot_2026, "harvest_year": 2027, "land_use_code": "142"},
    )

    assert (locked.status_code, locked.json()["detail"]) == (409, "harvest_year_locked")
    assert farm.admin.client.get(plan_url(farm, 2026)).json()["locked"] is True


def test_every_edit_is_checked_and_a_batch_with_one_bad_edit_changes_nothing(
    farm: Farm, areas: Areas
) -> None:
    wheat = seed(farm, WHEAT_SEED)
    rye = seed(farm, RYE_SEED)
    plot = areas.plot_2026
    good = {"plot_id": plot, "harvest_year": 2027, "land_use_code": "142"}

    def refused(bad: dict[str, Any]) -> str:
        response = edit(farm.admin, farm, 2026, good, bad)
        assert response.status_code == 422, response.text
        return str(response.json()["detail"])

    assert refused({**good, "plot_id": areas.plot_2027_a}) == "plot_not_in_harvest_year"
    assert refused({**good, "plot_id": areas.elsewhere_plot}) == "plot_not_in_harvest_year"
    assert refused({**good, "harvest_year": 2026}) == "harvest_year_outside_plan"
    assert refused({**good, "harvest_year": 2030}) == "harvest_year_outside_plan"
    assert refused({**good, "land_use_code": "XYZ"}) == "unknown_land_use"
    assert refused({**good, "seed_id": wheat}) == "seed_not_for_land_use"
    assert refused({**good, "land_use_code": None, "seed_id": rye}) == "seed_without_land_use"
    assert entries(farm, 2026) == []
    assert edit(farm.admin, farm, 2026, {**good, "seed_id": rye}).status_code == 200
