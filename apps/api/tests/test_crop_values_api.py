from typing import Any

from tests.farm_fixtures import Areas, Farm, Person

SUNFLOWER, RYE, SOY = "307", "142", "308"


def values(person: Person, farm: Farm) -> dict[str, Any]:
    response = person.client.get(f"/api/farms/{farm.id}/crop-values")
    assert response.status_code == 200, response.text
    return {entry["key"]: entry for entry in response.json()}


def put(person: Person, farm: Farm, key: str, **body: Any) -> Any:
    return person.client.put(f"/api/farms/{farm.id}/crop-values/{key}", json=body)


def seed(farm: Farm, land_use_code: str, name: str) -> str:
    response = farm.admin.client.post(
        f"/api/farms/{farm.id}/farm-inputs",
        json={"kind": "seed", "name": name, "land_use_code": land_use_code},
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def insight(person: Person, farm: Farm, codes: list[str], **body: Any) -> Any:
    response = person.client.post(
        f"/api/farms/{farm.id}/standard-rotations/insight",
        json={"land_use_codes": codes, "position": len(codes), **body},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_reference_values_carry_their_source_and_missing_ones_are_absent(
    farm: Farm, areas: Areas
) -> None:
    listed = values(farm.advisor, farm)

    sunflower, lupin = listed["sunflower"], listed["lupin"]
    assert sunflower["grown"] is True
    assert (sunflower["land_use_code"], lupin["land_use_code"] is not None) == (SUNFLOWER, True)
    assert sunflower["reference"]["margin"] == 568.05
    assert "Deckungsbeiträge" in sunflower["reference"]["margin_source"]["citation"]
    assert sunflower["reference"]["break_min"] == 6
    assert (lupin["reference"]["margin"], lupin["reference"]["n_min"]) == (None, None)
    assert lupin["grown"] is False


def test_farm_values_are_kept_per_crop_and_variety_and_removed_when_empty(
    farm: Farm, areas: Areas
) -> None:
    variety = seed(farm, SUNFLOWER, "Sorte A")

    put(farm.worker, farm, "sunflower", gross_margin_eur_ha=600, break_years=4)
    put(farm.worker, farm, "sunflower", seed_id=variety, gross_margin_eur_ha=650)
    set_both = values(farm.admin, farm)["sunflower"]
    cleared = put(farm.admin, farm, "sunflower").json()

    assert set_both["own"]["gross_margin_eur_ha"] == 600
    assert set_both["seeds"][0]["own"] == {
        "break_years": None,
        "n_effect_kg_ha": None,
        "gross_margin_eur_ha": 650,
    }
    assert cleared["own"]["gross_margin_eur_ha"] is None
    assert cleared["seeds"][0]["own"]["gross_margin_eur_ha"] == 650


def test_advisors_read_only_and_a_seed_must_be_of_the_crop(farm: Farm, areas: Areas) -> None:
    rye = seed(farm, RYE, "Roggen")

    advisor = put(farm.advisor, farm, "sunflower", gross_margin_eur_ha=1)
    wrong_seed = put(farm.admin, farm, "sunflower", seed_id=rye, gross_margin_eur_ha=1)
    unknown = put(farm.admin, farm, "nothing", gross_margin_eur_ha=1)

    assert advisor.status_code == 403
    assert (wrong_seed.status_code, wrong_seed.json()["detail"]) == (422, "seed_not_for_crop")
    assert unknown.status_code == 404


def test_insight_offers_habit_crops_with_their_facts_and_notes(farm: Farm, areas: Areas) -> None:
    put(farm.admin, farm, "soy", gross_margin_eur_ha=700)

    result = insight(farm.advisor, farm, [SUNFLOWER], include_new=True)

    offered = {c["code"]: c for c in result["candidates"]}
    assert result["candidates"][0]["reason"]["kind"] == "followed"
    assert offered[SUNFLOWER]["reason"] == {"kind": "grown", "years": 1}
    assert offered[SOY]["reason"] == {"kind": "new"}
    assert offered[SOY]["facts"]["margin"] == 700
    assert offered[SOY]["facts"]["margin_source"]["own"] is True
    assert offered[SUNFLOWER]["notes"][0]["kind"] == "rotation_break"
    assert offered[SUNFLOWER]["notes"][0]["between"] == 0
    assert result["years"][0]["facts"]["margin"] == 568.05
    assert result["margin"] == {"average": 568.05, "known": 1, "count": 1}
