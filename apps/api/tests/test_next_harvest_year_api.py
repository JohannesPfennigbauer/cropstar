from typing import Any

from tests.farm_fixtures import Areas, Farm

OATS, RYE, SUNFLOWER = "155", "142", "307"


def next_url(farm: Farm, year: int) -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/next"


def plots(farm: Farm, year: int) -> list[dict[str, Any]]:
    response = farm.advisor.client.get(f"/api/farms/{farm.id}/plots", params={"harvest_year": year})
    return sorted((f["properties"] for f in response.json()["features"]), key=lambda p: p["number"])


def plan(farm: Farm, year: int) -> dict[str, Any]:
    response = farm.advisor.client.get(
        f"/api/farms/{farm.id}/harvest-years/{year}/planning/crop-plan"
    )
    return dict(response.json())


def test_the_next_year_starts_from_the_plots_and_their_crop_plan(farm: Farm, areas: Areas) -> None:
    rotation = farm.admin.client.post(
        f"/api/farms/{farm.id}/standard-rotations",
        json={"name": "Hauptfolge", "land_use_codes": [RYE, OATS, SUNFLOWER]},
    ).json()
    farm.admin.client.post(
        f"/api/farms/{farm.id}/harvest-years/2027/planning/edits",
        json={
            "edits": [
                {
                    "kind": "crop_plan",
                    "plot_id": areas.plot_2027_a,
                    "harvest_year": year,
                    "land_use_code": code,
                }
                for year, code in ((2028, OATS), (2029, RYE), (2030, SUNFLOWER))
            ]
            + [
                {
                    "kind": "rotation",
                    "plot_id": areas.plot_2027_a,
                    "standard_rotation_id": rotation["id"],
                }
            ]
        },
    )

    created = farm.admin.client.post(next_url(farm, 2027))
    new = plots(farm, 2028)

    assert created.status_code == 201, created.text
    assert created.json() == {"harvest_year": 2028, "fields": 1, "plots": 2, "unplanned": 1}
    assert [(p["number"], p["land_use_code"]) for p in new] == [(1, OATS), (2, "unplanned")]
    assert new[0]["land_use_name"] == "SOMMERHAFER"
    assert new[1]["land_use_name"] == "NOCH NICHT GEPLANT"
    assert {(p["provenance"]["source"], p["provenance"]["borrowed_from_year"]) for p in new} == {
        ("borrowed", 2027)
    }
    # The later plan years move on with the ground; the plan made in 2027 stays as history.
    assert [(e["harvest_year"], e["land_use_code"]) for e in plan(farm, 2028)["entries"]] == [
        (2029, RYE),
        (2030, SUNFLOWER),
    ]
    assert len(plan(farm, 2027)["entries"]) == 3
    assert plan(farm, 2028)["assignments"] == [
        {"plot_id": new[0]["id"], "standard_rotation_id": rotation["id"]}
    ]
    lineage = farm.advisor.client.get(f"/api/farms/{farm.id}/plots/{new[0]['id']}/lineage").json()
    assert areas.plot_2027_a in str(lineage)


def test_only_admins_start_a_year_that_does_not_exist_yet(farm: Farm, areas: Areas) -> None:
    worker = farm.worker.client.post(next_url(farm, 2027))
    exists = farm.admin.client.post(next_url(farm, 2026))
    empty = farm.admin.client.post(next_url(farm, 2031))

    assert worker.status_code == 403
    assert (exists.status_code, exists.json()["detail"]) == (409, "harvest_year_exists")
    assert (empty.status_code, empty.json()["detail"]) == (404, "harvest_year_not_found")
    assert plots(farm, 2028) == []
