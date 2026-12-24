import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from cropstar_api import plot_lineage
from cropstar_api.models import AreaSource, Field, Plot
from tests.farm_fixtures import Areas, Farm


def settings_url(farm: Farm, year: int) -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/settings"


def details_url(farm: Farm, plot_id: str) -> str:
    return f"/api/farms/{farm.id}/plots/{plot_id}/fertilisation"


ORGANIC = {
    "organic": True,
    "oepul_measures": ["16", "1B", "6"],
    "oepul16_factor": "0.80",
    "keeps_animals": False,
    "irrigates": False,
    "n_consuming_rotation": True,
    "seat_kg_number": 13029,
}


def test_a_new_harvest_year_starts_as_an_independent_copy_of_the_last(
    farm: Farm, areas: Areas
) -> None:
    empty = farm.worker.client.get(settings_url(farm, 2026)).json()
    stated = farm.admin.client.put(settings_url(farm, 2026), json=ORGANIC)

    copied = farm.worker.client.get(settings_url(farm, 2027)).json()
    farm.admin.client.put(settings_url(farm, 2027), json=ORGANIC | {"oepul_measures": ["1B"]})
    earlier = farm.worker.client.get(settings_url(farm, 2026)).json()

    assert (empty["organic"], empty["oepul_measures"], empty["copied_from_year"]) == (
        None,
        [],
        None,
    )
    assert stated.status_code == 200, stated.text
    assert copied["copied_from_year"] == 2026
    assert copied["oepul_measures"] == ["1B", "6", "16"]
    assert (copied["organic"], copied["seat_kg_number"]) == (True, 13029)
    assert earlier["oepul_measures"] == ["1B", "6", "16"]


def test_settings_are_for_admins_checked_and_frozen_in_a_locked_year(
    farm: Farm, areas: Areas
) -> None:
    worker = farm.worker.client.put(settings_url(farm, 2026), json=ORGANIC)
    unknown = farm.admin.client.put(settings_url(farm, 2026), json={"oepul_measures": ["99"]})
    factor = farm.admin.client.put(
        settings_url(farm, 2026), json={"oepul_measures": ["6"], "oepul16_factor": "0.8"}
    )
    farm.admin.client.put(f"/api/farms/{farm.id}/harvest-years/2026/lock")
    locked = farm.admin.client.put(settings_url(farm, 2026), json=ORGANIC)

    assert (worker.status_code, worker.json()["detail"]) == (403, "forbidden_for_role")
    assert unknown.status_code == factor.status_code == 422
    assert (locked.status_code, locked.json()["detail"]) == (409, "harvest_year_locked")


def test_plot_details_are_checked_against_the_law_and_the_land_use(
    farm: Farm, areas: Areas
) -> None:
    farm.admin.client.patch(
        f"/api/farms/{farm.id}/fields/{areas.field_2027}", json={"ackerzahl": 25}
    )
    rye = areas.plot_2027_a

    def patch(body: dict[str, object], plot_id: str = rye) -> tuple[int, object]:
        response = farm.admin.client.patch(details_url(farm, plot_id), json=body)
        return response.status_code, response.json().get("detail")

    # A level counts only with a reason, a cap only with a source; both are saved as entered.
    assert patch({"yield_level": "medium"}) == (200, None)
    assert patch({"yield_level": "high1", "yield_level_reason": "Mittel 2021-2025"}) == (
        422,
        "high_yield_level_below_ackerzahl_30",
    )
    assert patch({"crop_variant": "sommerbraugerste"}) == (422, "crop_variant_not_for_land_use")
    assert patch({"predecessor_class": "erfunden"}) == (422, "unknown_predecessor_class")
    assert patch({"cap_kg_n_per_ha": 40}) == (200, None)
    assert patch({"cap_kg_n_per_ha": None, "yield_level": None}) == (200, None)

    saved = farm.admin.client.patch(
        details_url(farm, rye),
        json={
            "yield_level": "medium",
            "yield_level_reason": "Mittel 2021-2025",
            "predecessor_class": "gruenbrache_mehrj_10_60",
            "fertilisation_note": "  ",
        },
    )
    partial = farm.admin.client.patch(details_url(farm, rye), json={"legume_cap_condition": True})

    assert saved.status_code == 200, saved.text
    assert partial.json() | {"plot_id": None} == {
        "plot_id": None,
        "yield_level": "medium",
        "yield_level_reason": "Mittel 2021-2025",
        "crop_variant": None,
        "predecessor_class": "gruenbrache_mehrj_10_60",
        "legume_cap_condition": True,
        "cap_kg_n_per_ha": None,
        "cap_source": None,
        "fertilisation_note": None,
        "starting_carry": None,
        "cover_crop_credit": None,
        "expected_yield_t_per_ha": None,
    }


def test_only_admins_state_plot_details_and_not_in_a_locked_year(farm: Farm, areas: Areas) -> None:
    worker = farm.worker.client.patch(
        details_url(farm, areas.plot_2027_a), json={"legume_cap_condition": True}
    )
    stranger = farm.admin.client.patch(
        details_url(farm, areas.elsewhere_plot), json={"legume_cap_condition": True}
    )
    farm.admin.client.put(f"/api/farms/{farm.id}/harvest-years/2027/lock")
    locked = farm.admin.client.patch(
        details_url(farm, areas.plot_2027_a), json={"legume_cap_condition": True}
    )

    assert worker.status_code == 403
    assert stranger.status_code == 404
    assert (locked.status_code, locked.json()["detail"]) == (409, "harvest_year_locked")


def test_kg_number_and_ackerzahl_are_proposed_along_the_lineage(
    farm: Farm, areas: Areas, db: Session
) -> None:
    farm.admin.client.patch(
        f"/api/farms/{farm.id}/fields/{areas.field_2026}",
        json={"kg_number": 13029, "ackerzahl": 48},
    )
    field_2026 = db.get_one(Field, uuid.UUID(areas.field_2026))
    # A later year on the same ground arrives without either.
    field_2028 = Field(
        farm_id=field_2026.farm_id,
        harvest_year=2028,
        number=7,
        land_use_code="A",
        land_use_name="ACKERLAND",
        declared_area_ha=1,
        geometry=db.get_one(Field, uuid.UUID(areas.field_2027)).geometry,
        geometry_source=AreaSource.EAMA_EXPORT,
        imported_at=datetime.now(UTC),
    )
    db.add(field_2028)
    db.flush()
    db.add(
        Plot(
            field_id=field_2028.id,
            number=1,
            land_use_code="308",
            land_use_name="SOJABOHNEN",
            declared_area_ha=1,
            geometry=field_2028.geometry,
            geometry_source=AreaSource.EAMA_EXPORT,
            imported_at=datetime.now(UTC),
        )
    )
    plot_lineage.relink(db, field_2026.farm_id, 2027)
    plot_lineage.relink(db, field_2026.farm_id, 2028)
    db.commit()

    fields = {
        f["properties"]["number"]: f["properties"]
        for year in (2027, 2028)
        for f in farm.worker.client.get(
            f"/api/farms/{farm.id}/fields", params={"harvest_year": year}
        ).json()["features"]
    }

    assert (fields[1]["kg_number"], fields[1]["ackerzahl"]) == (13029, 48)
    assert (fields[7]["kg_number"], fields[7]["ackerzahl"]) == (13029, 48)
