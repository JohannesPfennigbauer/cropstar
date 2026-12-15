import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.orm import Session

from cropstar_api import plot_lineage
from cropstar_api.models import AreaSource, Field, Plot
from tests.farm_fixtures import Areas, Farm
from tests.test_crop_log_api import done_on, mark_imported

# NAPV Anlage 5 (Neudorf bei Staatz): Table 2 caps apply.
ANLAGE5_KG = 13029
MANURE = {
    "kind": "fertiliser",
    "name": "Rindermist",
    "category": "solid_manure",
    "unit": "t",
    "total_n": 5,
    "value_source": "standard_value",
    "source_reference": "RSD, 8. Auflage",
}


def settings_url(farm: Farm, year: int = 2026) -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/settings"


def without_irrigation(farm: Farm, year: int = 2026) -> None:
    response = farm.admin.client.put(settings_url(farm, year), json={"irrigates": False})
    assert response.status_code == 200, response.text


def report_url(farm: Farm, year: int = 2026) -> str:
    return f"/api/farms/{farm.id}/harvest-years/{year}/fertiliser-report"


def field_url(farm: Farm, field_id: str) -> str:
    return f"/api/farms/{farm.id}/fields/{field_id}"


def peas_before(db: Session, farm: Farm) -> None:
    """A 2025 Field with Körnererbsen on the ground of the 2026 Plot."""
    field_2026 = db.get_one(Field, uuid.UUID(_field_2026(db, farm)))
    field = Field(
        farm_id=field_2026.farm_id,
        harvest_year=2025,
        number=1,
        land_use_code="A",
        land_use_name="ACKERLAND",
        declared_area_ha=1,
        geometry=field_2026.geometry,
        geometry_source=AreaSource.EAMA_EXPORT,
        imported_at=datetime.now(UTC),
    )
    db.add(field)
    db.flush()
    db.add(
        Plot(
            field_id=field.id,
            number=1,
            land_use_code="201",
            land_use_name="KÖRNERERBSEN",
            declared_area_ha=1,
            geometry=field_2026.geometry,
            geometry_source=AreaSource.EAMA_EXPORT,
            imported_at=datetime.now(UTC),
        )
    )
    plot_lineage.relink(db, field.farm_id, 2025)
    db.commit()


def _field_2026(db: Session, farm: Farm) -> str:
    return str(db.query(Field.id).filter_by(farm_id=uuid.UUID(farm.id), harvest_year=2026).scalar())


def manure(farm: Farm, amount: float, **extra: Any) -> dict[str, Any]:
    response = farm.admin.client.post(f"/api/farms/{farm.id}/farm-inputs", json=MANURE | extra)
    assert response.status_code == 201, response.text
    assert response.json()["category"] == "solid_manure"
    return {
        "type": "fertilisation",
        "farm_input_id": response.json()["id"],
        "amount": amount,
        "unit": "t_per_ha",
    }


def test_the_field_balance_follows_the_napv_and_explains_every_figure(
    farm: Farm, areas: Areas, db: Session
) -> None:
    peas_before(db, farm)
    without_irrigation(farm)
    kg = farm.admin.client.patch(field_url(farm, areas.field_2026), json={"kg_number": ANLAGE5_KG})
    assert kg.status_code == 200, kg.text
    spreading = manure(farm, 10)
    done_on(farm.worker, farm, [areas.plot_2026], "fertilisation", spreading, "2025-10-13")
    imported = done_on(
        farm.admin, farm, [areas.plot_2026], "fertilisation", spreading, "2026-03-01"
    )
    mark_imported(db, farm, imported["id"])
    harvest = {"type": "harvest", "product": "grain", "yield_t_per_ha": 2.5}
    done_on(farm.worker, farm, [areas.plot_2026], "harvest", harvest, "2026-09-10")

    report = farm.advisor.client.get(report_url(farm)).json()

    (row,) = report["rows"]
    assert (row["plot"]["land_use_name"], row["plot"]["kg_number"]) == ("SONNENBLUMEN", ANLAGE5_KG)
    assert (row["plot"]["field_name"], row["plot"]["land_use_category"]) == ("Feld 1", "oilseeds")
    assert (row["crop"]["key"], row["area_type"], row["yield_level"]) == (
        "sonnenblume",
        "anlage5",
        "medium",
    )
    assert row["cap"]["value"] == 55
    assert row["cap"]["citation"] == {
        "source_id": "napv",
        "ref": "Anlage 3 Abschn. I Tab. 2",
        "note": None,
    }
    assert row["credit"]["value"] == 20
    assert row["credit_parts"][0]["predecessor"]["land_use_name"] == "KÖRNERERBSEN"
    assert row["allowed"]["value"] == 35
    # Two spreadings of 10 t * 5 kg N * (1 - 0.09) * 0.5, the one dated in 2025 included.
    assert row["applied"]["value"] == 45.5
    assert [p["effective_n"] for p in row["applied_parts"]] == [22.75, 22.75]
    assert (row["removal"]["value"], row["removal_detail"]["factor_kg_n_per_t"]) == (65, 26)
    assert row["balance_per_ha"]["value"] == 0.5
    assert row["balance_per_plot"]["value"] == 0.25
    assert row["exceeded_by"] == 10.5
    assert row["missing"] == []
    assert [s["id"] for s in report["sources"]] == [
        "napv",
        "srl_oepul",
        "ama_dw",
        "eu_organic",
        "wrg",
    ]


def test_the_whole_farm_part_sums_the_field_balance_with_its_checks(
    farm: Farm, areas: Areas, db: Session
) -> None:
    peas_before(db, farm)
    settings = {
        "irrigates": False,
        "organic": True,
        "keeps_animals": False,
        "n_consuming_rotation": False,
    }
    assert farm.admin.client.put(settings_url(farm), json=settings).status_code == 200
    farm.admin.client.patch(field_url(farm, areas.field_2026), json={"kg_number": ANLAGE5_KG})
    spreading = manure(farm, 10, origin="contract", origin_partner="Biohof Nachbar")
    done_on(farm.worker, farm, [areas.plot_2026], "fertilisation", spreading, "2026-03-01")
    harvest = {"type": "harvest", "product": "grain", "yield_t_per_ha": 2.5}
    done_on(farm.worker, farm, [areas.plot_2026], "harvest", harvest, "2026-09-10")

    report = farm.worker.client.get(report_url(farm)).json()

    whole = report["whole_farm"]
    # 10 t * 5 kg N/t on 0.5 ha, taken over under contract.
    assert (whole["area_ha"], whole["fertilised_area_ha"]) == (0.5, 0.5)
    assert whole["manure"] == {"kg": 25.0, "missing": []}
    assert whole["taken_over"]["kg"] == 25.0
    (line,) = whole["lines"]
    assert line["by_origin"] == [{"origin": "contract", "kg": 25.0}]
    assert (whole["napv_manure"]["per_ha"], whole["napv_manure"]["result"]) == (50.0, "met")
    assert whole["organic_manure"]["citation"]["source_id"] == "eu_organic"
    assert (whole["wrg"]["limit"], whole["wrg"]["limit_kg_n_per_ha"]) == ("wrg", 175.0)
    # The annually effective N is the field balance's applied N over the area.
    (row,) = report["rows"]
    assert whole["effective"]["kg"] == pytest.approx(row["applied"]["value"] * 0.5, abs=0.01)
    assert whole["demand"]["demand_kg"] == pytest.approx(row["allowed"]["value"] * 0.5)
    assert whole["mineral_on_organic"] == []


def test_what_is_missing_is_listed_and_never_counted_as_zero(
    farm: Farm, areas: Areas, db: Session
) -> None:
    peas_before(db, farm)
    without_irrigation(farm)
    item = farm.admin.client.post(
        f"/api/farms/{farm.id}/farm-inputs", json=MANURE | {"category": None}
    ).json()
    spreading = {
        "type": "fertilisation",
        "farm_input_id": item["id"],
        "amount": 10,
        "unit": "t_per_ha",
    }
    done_on(farm.worker, farm, [areas.plot_2026], "fertilisation", spreading, "2026-03-01")

    (row,) = farm.worker.client.get(report_url(farm)).json()["rows"]

    assert row["cap"] == {
        "value": None,
        "citation": None,
        "rule": None,
        "missing": ["kg_number", "yield"],
    }
    assert row["applied"]["value"] is None and row["balance_per_ha"]["value"] is None
    assert {(m["what"], m["farm_input_name"]) for m in row["missing"]} == {
        ("kg_number", None),
        ("yield", None),
        ("fertiliser_category", "Rindermist"),
    }


def test_only_admins_set_the_kg_number_and_not_in_a_locked_year(farm: Farm, areas: Areas) -> None:
    worker = farm.worker.client.patch(field_url(farm, areas.field_2026), json={"kg_number": 1})
    stranger = farm.stranger.client.patch(field_url(farm, areas.field_2026), json={"kg_number": 1})
    invalid = farm.admin.client.patch(field_url(farm, areas.field_2026), json={"kg_number": 0})
    farm.admin.client.put(f"/api/farms/{farm.id}/harvest-years/2026/lock")
    locked = farm.admin.client.patch(field_url(farm, areas.field_2026), json={"kg_number": 1})

    assert (worker.status_code, worker.json()["detail"]) == (403, "forbidden_for_role")
    assert stranger.status_code == 404
    assert invalid.status_code == 422
    assert (locked.status_code, locked.json()["detail"]) == (409, "harvest_year_locked")
    lock = farm.worker.client.get(report_url(farm)).json()["lock"]
    assert lock["locked_by"]["id"] == farm.admin.id


def test_the_report_stays_inside_its_farm_and_names_its_identity_only_to_admins(
    farm: Farm, areas: Areas
) -> None:
    farm.admin.client.patch(f"/api/farms/{farm.id}", json={"ama_farm_number": "1234567"})

    stranger = farm.stranger.client.get(report_url(farm))
    admin = farm.admin.client.get(report_url(farm)).json()["header"]
    worker = farm.worker.client.get(report_url(farm)).json()["header"]

    assert (stranger.status_code, stranger.json()["detail"]) == (404, "farm_not_found")
    assert admin["ama_farm_number"] == "1234567"
    assert (worker["ama_farm_number"], worker["identity_visible"]) == (None, False)
    rows = farm.admin.client.get(report_url(farm, 2027)).json()["rows"]
    assert {r["plot"]["id"] for r in rows} == {areas.plot_2027_a, areas.plot_2027_b}


GWA = {"irrigates": False, "oepul_measures": ["16"], "oepul16_factor": "0.80"}


def test_the_oepul_16_carry_over_reaches_the_next_harvest_year(
    farm: Farm, areas: Areas, db: Session
) -> None:
    for year in (2026, 2027):
        assert farm.admin.client.put(settings_url(farm, year), json=GWA).status_code == 200
    for field in (areas.field_2026, areas.field_2027):
        farm.admin.client.patch(field_url(farm, field), json={"kg_number": ANLAGE5_KG})
    # 2026 has no year before in Cropstar: its carry-over and predecessor are stated.
    details = {"starting_carry": 0, "predecessor_class": "nicht_angefuehrt"}
    farm.admin.client.patch(
        f"/api/farms/{farm.id}/plots/{areas.plot_2026}/fertilisation", json=details
    )
    done_on(farm.worker, farm, [areas.plot_2026], "fertilisation", manure(farm, 40), "2026-03-01")
    harvest = {"type": "harvest", "product": "grain", "yield_t_per_ha": 2.5}
    done_on(farm.worker, farm, [areas.plot_2026], "harvest", harvest, "2026-09-10")

    (sunflowers,) = farm.worker.client.get(report_url(farm, 2026)).json()["rows"]
    rows = {
        r["plot"]["id"]: r for r in farm.worker.client.get(report_url(farm, 2027)).json()["rows"]
    }

    # 40 t * 5 kg N * 0.91 * 0.5 = 91 applied, 2.5 t * 26 = 65 removed.
    assert sunflowers["balance_per_ha"]["value"] == 26
    assert [n["kind"] for n in sunflowers["notices"]] == ["carry_over"]
    rye = rows[areas.plot_2027_a]
    assert (rye["carry_basis"], rye["carry"]["value"]) == ("computed", 20.8)
    assert rye["carry_parts"][0]["balance"] == 26
    assert rye["carry"]["citation"]["source_id"] == "srl_oepul"
