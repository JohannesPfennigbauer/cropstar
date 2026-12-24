"""Which Land Uses a Farm counts as active: a filter setting, never a figure."""

from typing import Any

from tests.farm_fixtures import Areas, Farm


def url(farm: Farm, code: str = "") -> str:
    base = f"/api/farms/{farm.id}/active-land-uses"
    return f"{base}/{code}" if code else base


def active_of(farm: Farm, code: str) -> bool:
    rows: list[dict[str, Any]] = farm.advisor.client.get(url(farm)).json()
    return bool(next(row["active"] for row in rows if row["code"] == code))


def plot_active(farm: Farm, plot_id: str) -> bool:
    response = farm.advisor.client.get(f"/api/farms/{farm.id}/plots/{plot_id}")
    return bool(response.json()["properties"]["active"])


def test_admins_state_what_counts_as_active_and_plots_follow(farm: Farm, areas: Areas) -> None:
    rows = farm.advisor.client.get(url(farm)).json()
    code = next(row["code"] for row in rows if row["active"])
    plot = next(
        f["id"]
        for f in farm.advisor.client.get(
            f"/api/farms/{farm.id}/plots", params={"harvest_year": 2026}
        ).json()["features"]
        if f["properties"]["land_use_code"] == code
    )
    assert plot_active(farm, plot)

    worker = farm.worker.client.put(url(farm, code), json={"active": False})
    admin = farm.admin.client.put(url(farm, code), json={"active": False})

    assert (worker.status_code, admin.status_code) == (403, 204)
    assert not active_of(farm, code)
    assert not plot_active(farm, plot)
