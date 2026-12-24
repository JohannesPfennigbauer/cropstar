from typing import Any

import pytest

from cropstar_api import rotation_knowledge
from cropstar_api.rotation_knowledge import Break, Knowledge, PairNote, Source
from tests.farm_fixtures import Areas, Farm, Person

SUNFLOWER, RYE, OATS, FALLOW = "307", "142", "155", "771"


def rotations_url(farm: Farm, suffix: str = "") -> str:
    return f"/api/farms/{farm.id}/standard-rotations{suffix}"


def create(farm: Farm, name: str, codes: list[str], **extra: Any) -> dict[str, Any]:
    response = farm.admin.client.post(
        rotations_url(farm), json={"name": name, "land_use_codes": codes, **extra}
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def listed(farm: Farm) -> list[tuple[str, bool]]:
    return [
        (r["name"], r["is_default"]) for r in farm.worker.client.get(rotations_url(farm)).json()
    ]


def plan(person: Person, farm: Farm, year: int) -> dict[str, Any]:
    response = person.client.get(f"/api/farms/{farm.id}/harvest-years/{year}/planning/crop-plan")
    assert response.status_code == 200, response.text
    return dict(response.json())


def edit(person: Person, farm: Farm, year: int, *edits: dict[str, Any]) -> Any:
    return person.client.post(
        f"/api/farms/{farm.id}/harvest-years/{year}/planning/edits", json={"edits": list(edits)}
    )


def suggested(farm: Farm, year: int, plot: str) -> list[tuple[int, str, str]]:
    return [
        (s["harvest_year"], s["land_use_code"], s["origin"]["kind"])
        for s in plan(farm.advisor, farm, year)["suggestions"]
        if s["plot_id"] == plot
    ]


def test_there_is_always_exactly_one_default_rotation(farm: Farm) -> None:
    main = create(farm, "Hauptfolge", [RYE, OATS, SUNFLOWER])
    light = create(farm, "Leichte Böden", [RYE, OATS], is_default=True)
    farm.admin.client.patch(rotations_url(farm, f"/{main['id']}"), json={"is_default": True})
    after_patch = listed(farm)
    farm.admin.client.delete(rotations_url(farm, f"/{main['id']}"))

    assert main["is_default"] is True
    assert light["is_default"] is True
    assert after_patch == [("Hauptfolge", True), ("Leichte Böden", False)]
    assert listed(farm) == [("Leichte Böden", True)]


def test_rotations_are_ordered_named_uniquely_and_kept_by_admins(farm: Farm) -> None:
    first = create(farm, "A", [RYE])
    second = create(farm, "B", [OATS])

    taken = farm.admin.client.patch(rotations_url(farm, f"/{second['id']}"), json={"name": "a"})
    unknown = farm.admin.client.post(
        rotations_url(farm), json={"name": "C", "land_use_codes": ["XYZ"]}
    )
    worker = farm.worker.client.post(
        rotations_url(farm), json={"name": "C", "land_use_codes": [RYE]}
    )
    ordered = farm.admin.client.put(
        rotations_url(farm, "/order"), json={"ids": [second["id"], first["id"]]}
    )

    assert (taken.status_code, taken.json()["detail"]) == (422, "name_taken")
    assert (unknown.status_code, unknown.json()["detail"]) == (422, "unknown_land_use")
    assert worker.status_code == 403
    assert [r["name"] for r in ordered.json()] == ["B", "A"]
    assert first["land_uses"] == [{"code": RYE, "name": "WINTERROGGEN"}]


def test_suggestions_follow_the_default_rotation_from_the_plots_land_use(
    farm: Farm, areas: Areas
) -> None:
    rotation = create(farm, "Hauptfolge", [RYE, OATS, SUNFLOWER])

    result = plan(farm.advisor, farm, 2026)
    first = next(s for s in result["suggestions"] if s["plot_id"] == areas.plot_2026)

    assert suggested(farm, 2026, areas.plot_2026) == [
        (2027, RYE, "standard_rotation"),
        (2028, OATS, "standard_rotation"),
        (2029, SUNFLOWER, "standard_rotation"),
    ]
    assert first["origin"] == {
        "kind": "standard_rotation",
        "rotation_id": rotation["id"],
        "rotation_name": "Hauptfolge",
        "position": 1,
    }
    assert first["land_use_name"] == "WINTERROGGEN"


def test_outside_any_rotation_the_farms_most_frequent_successor_is_suggested(
    farm: Farm, areas: Areas
) -> None:
    # On this Farm, rye and fallow have each followed sunflowers once.
    result = plan(farm.advisor, farm, 2026)

    assert suggested(farm, 2026, areas.plot_2026) == [(2027, RYE, "frequent_successor")]
    assert result["successors"][SUNFLOWER] == [
        {"code": RYE, "count": 1},
        {"code": FALLOW, "count": 1},
    ]
    assert suggested(farm, 2027, areas.plot_2027_b) == []


def test_a_plot_follows_its_own_rotation_and_planned_years_continue_the_chain(
    farm: Farm, areas: Areas
) -> None:
    create(farm, "Hauptfolge", [RYE, OATS, SUNFLOWER])
    short = create(farm, "Kurz", [SUNFLOWER, OATS])
    plot = areas.plot_2026

    assigned = edit(
        farm.worker,
        farm,
        2026,
        {"kind": "rotation", "plot_id": plot, "standard_rotation_id": short["id"]},
        {"kind": "crop_plan", "plot_id": plot, "harvest_year": 2028, "land_use_code": RYE},
    )

    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["assignments"] == [
        {"plot_id": plot, "standard_rotation_id": short["id"]}
    ]
    # 2027 from "Kurz"; 2028 is planned; rye is not in "Kurz" and never had a successor here,
    # so 2029 stays open.
    assert suggested(farm, 2026, plot) == [(2027, OATS, "standard_rotation")]


def test_assigning_a_rotation_is_checked_like_every_planning_edit(farm: Farm, areas: Areas) -> None:
    other = farm.stranger.client.post(
        f"/api/farms/{farm.stranger.client.get('/api/me').json()['memberships'][0]['farm']['id']}"
        "/standard-rotations",
        json={"name": "Fremd", "land_use_codes": [RYE]},
    ).json()

    foreign = edit(
        farm.admin,
        farm,
        2026,
        {"kind": "rotation", "plot_id": areas.plot_2026, "standard_rotation_id": other["id"]},
    )
    advisor = edit(
        farm.advisor,
        farm,
        2026,
        {"kind": "rotation", "plot_id": areas.plot_2026, "standard_rotation_id": None},
    )

    assert (foreign.status_code, foreign.json()["detail"]) == (422, "standard_rotation_not_found")
    assert advisor.status_code == 403


def test_planned_and_suggested_years_carry_rotation_breaks_and_notes_with_their_source(
    farm: Farm, areas: Areas, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = Source(
        "lit", "Merkblatt", "Fruchtfolge-Merkblatt", "https://example.at/ff.pdf", "2026-12-22"
    )
    known = Knowledge(
        crop_of={SUNFLOWER: "sunflower", RYE: "rye"},
        breaks={"sunflower": Break("sunflower", "Sonnenblume", "Sunflower", 3, 3, "lit", "S. 4")},
        pair_notes={
            ("oilseeds", "cereals"): (
                PairNote("oilseeds", "cereals", "Getreide nach Öl", "", "lit", "S. 7"),
            )
        },
        sources={"lit": source},
    )
    monkeypatch.setattr(rotation_knowledge, "knowledge", lambda: known)
    create(farm, "Kurz", [SUNFLOWER, RYE])
    edit(
        farm.admin,
        farm,
        2026,
        {
            "kind": "crop_plan",
            "plot_id": areas.plot_2026,
            "harvest_year": 2027,
            "land_use_code": RYE,
        },
    )

    notes = [n for n in plan(farm.advisor, farm, 2026)["notes"] if n["plot_id"] == areas.plot_2026]

    # 2027 rye (planned) follows sunflowers; 2028 sunflowers (suggested) return after one year;
    # 2029 rye (suggested) follows sunflowers again.
    assert [(n["harvest_year"], n["kind"]) for n in notes] == [
        (2027, "rotation_note"),
        (2028, "rotation_break"),
        (2029, "rotation_note"),
    ]
    assert notes[0]["text_de"] == "Getreide nach Öl"
    assert notes[1]["last_year"] == 2026
    assert notes[1]["min_years_between"] == 3
    assert notes[1]["source"] == {
        "short": "Merkblatt",
        "citation": "Fruchtfolge-Merkblatt",
        "url": "https://example.at/ff.pdf",
        "ref": "S. 4",
        "own": False,
    }
