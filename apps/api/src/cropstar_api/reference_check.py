"""Checking a Farm in Cropstar against the reports it was migrated from.

The reference files are the Farm's eAMA exports, farmdok field lists and farmdok crop
production logs. For every Harvest Year this compares what Cropstar holds with them:

- a year with an eAMA export: the same Fields and Plots, the same Declared Area per Plot,
  geometry from the export;
- a year with only a farmdok field list: the same Plots and areas, geometry provisional and
  about as large as the Plot (borrowed by a wrong number, it would not be);
- every crop production log entry: a Done Task imported from it, on the same date, on
  Plots of the entry's Fields; entries without one are listed, to be explained;
- farmdok's crop production log against the one Cropstar produces: the same work on the same
  day on the same Fields, with the same crop, activity, product and amount. farmdok lists
  Fields, Cropstar Plots, so both are compared Field by Field. Crops, activities, products
  and units are mapped the way the import mapped them, including the Admin's remembered
  answers; layout and wording do not count.

Pure: parsed reports and the Farm's areas, Tasks and log (as the HTTP API returns them) in,
a list of findings out.
"""

import enum
import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

import numpy as np
import shapely
from shapely.geometry import shape

from cropstar_api.eama import AreaDeclaration
from cropstar_api.farmdok import crops
from cropstar_api.farmdok.crop_log import CropLog, CropLogEntry
from cropstar_api.farmdok.crop_log_plan import INPUT_KINDS, known_activity, recorded_amount
from cropstar_api.farmdok.field_list import FieldList

_HA = Decimal("0.0001")
# Borrowed geometry this much larger or smaller than the Plot is probably someone else's.
GEOMETRY_TOLERANCE = 0.2


class Severity(enum.StrEnum):
    OK = "ok"
    # Differs on purpose: Cropstar follows the law or a decision, and says why.
    EXPLAINED = "explained"
    # Needs a decision: a deliberate skip, or something to fix.
    CHECK = "check"
    MISMATCH = "mismatch"


@dataclass(frozen=True)
class Finding:
    harvest_year: int
    severity: Severity
    message: str


@dataclass(frozen=True)
class YearState:
    """A Harvest Year in Cropstar, as `GET /plots` and `GET /tasks` return it."""

    plots: Sequence[dict[str, Any]]
    tasks: Sequence[dict[str, Any]]


def check_eama(declaration: AreaDeclaration, state: YearState) -> list[Finding]:
    year = declaration.harvest_year
    declared = {(p.field_number, p.number): p.declared_area_ha for p in declaration.plots}
    held = _plots(state)
    findings = _compare_plots(year, declared, held, "im eAMA-Export")
    not_eama = sorted(k for k, p in held.items() if p["provenance"]["source"] != "eama_export")
    if not_eama:
        findings.append(
            Finding(year, Severity.MISMATCH, f"Geometrie nicht aus eAMA: {_keys(not_eama)}")
        )
    else:
        findings.append(Finding(year, Severity.OK, "Geometrie aller Schläge aus dem eAMA-Export"))
    return findings


def check_field_list(field_list: FieldList, state: YearState) -> list[Finding]:
    year = field_list.harvest_year
    declared = {(r.field_number, r.plot_number): r.plot_area_ha for r in field_list.rows}
    held = _plots(state)
    findings = _compare_plots(year, declared, held, "in der farmdok-Feldstücksliste")
    sources: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for key, plot in held.items():
        sources[plot["provenance"]["source"]].append(key)
    if sources.get("eama_export"):
        findings.append(
            Finding(year, Severity.CHECK, "Geometrie aus einem eAMA-Export statt vorläufig")
        )
    borrowed = len(sources.get("borrowed", []))
    if borrowed:
        years = {
            p["provenance"]["borrowed_from_year"]
            for p in held.values()
            if p["provenance"]["source"] == "borrowed"
        }
        origin = ", ".join(str(y) for y in sorted(years))
        findings.append(
            Finding(year, Severity.OK, f"{borrowed} Schläge mit vorläufiger Geometrie aus {origin}")
        )
    misfits = []
    for key in sorted(sources.get("borrowed", [])):
        plot = held[key]
        if plot.get("geometry") is None:
            continue
        size = _area_ha(plot["geometry"])
        area = float(plot["declared_area_ha"])
        if area > 0 and abs(size - area) > GEOMETRY_TOLERANCE * area:
            misfits.append(f"{key[0]}.{key[1]} ({area:.2f} ha, Geometrie {size:.2f} ha)")
    if misfits:
        findings.append(
            Finding(
                year,
                Severity.CHECK,
                f"Vorläufige Geometrie passt in der Größe nicht: {', '.join(misfits)}",
            )
        )
    if sources.get("none"):
        findings.append(
            Finding(
                year,
                Severity.CHECK,
                f"Ohne Geometrie (nichts zu übernehmen): {_keys(sorted(sources['none']))}",
            )
        )
    return findings


def check_crop_log(log: CropLog, state: YearState) -> list[Finding]:
    year = log.harvest_year
    imported = [
        t for t in state.tasks if (t.get("imported") or {}).get("kind") == "farmdok_crop_log"
    ]
    if not imported:
        return [Finding(year, Severity.MISMATCH, "Pflanzenbaujournal nicht importiert")]
    available = list(imported)
    missing = []
    for entry in log.entries:
        match = next(
            (
                t
                for t in available
                if _matches(t, entry.activity, entry.performed_on, entry.field_numbers)
            ),
            None,
        )
        if match is None:
            missing.append(entry)
        else:
            available.remove(match)
    findings = [
        Finding(
            year,
            Severity.OK if not missing else Severity.CHECK,
            f"{len(log.entries) - len(missing)} von {len(log.entries)} Journaleinträgen als "
            "erledigte Aufgaben importiert",
        )
    ]
    for entry in missing:
        fields = ", ".join(str(n) for n in entry.field_numbers)
        findings.append(
            Finding(
                year,
                Severity.CHECK,
                f"Nicht importiert (übersprungen?): Zeile {entry.row}, "
                f"{entry.performed_on:%d.%m.%Y} {entry.activity}, Feldstück {fields}, {entry.crop}",
            )
        )
    if available:
        findings.append(
            Finding(
                year,
                Severity.MISMATCH,
                f"{len(available)} importierte Aufgaben ohne passenden Journaleintrag",
            )
        )
    return findings


# ── Crop production log against farmdok's ──────────────────────────────────

_TYPE_NAMES = {
    "tillage": "Bodenbearbeitung",
    "mechanical_weed_control": "Mechanische Beikrautregulierung",
    "mulching": "Mulchen",
    "sowing": "Aussaat",
    "fertilisation": "Düngung",
    "harvest": "Ernte",
}
_UNIT_NAMES = {
    "kg_per_ha": "kg/ha",
    "t_per_ha": "t/ha",
    "m3_per_ha": "m³/ha",
    "l_per_ha": "l/ha",
    "seeds_per_m2": "Kö/m²",
    "seeds_per_ha": "Kö/ha",
}
# Amounts as the import recorded them; this only absorbs float noise and rounding on entry.
_AMOUNT_TOLERANCE = 1e-3


@dataclass(frozen=True)
class Assignments:
    """The Admin's remembered answers to farmdok terms, as the API lists them."""

    crops: dict[str, str]
    # None: entries with this activity were skipped.
    activities: dict[str, str | None]
    # None: imported without a Farm Input.
    products: dict[str, str | None]

    @classmethod
    def of(cls, rows: Sequence[dict[str, Any]]) -> "Assignments":
        def by(kind: str, key: str) -> dict[str, Any]:
            return {r["name"]: r[key] for r in rows if r["kind"] == kind}

        return cls(
            by("crop", "land_use_code"),
            by("activity", "operation_type"),
            by("product", "farm_input_id"),
        )


@dataclass(frozen=True)
class _Expected:
    """One Field's share of a farmdok entry, in Cropstar's terms; None means "any"."""

    entry: CropLogEntry
    field_number: int
    land_use_code: str | None
    operation_type: str
    detail: str | None
    # For sowing and fertilisation: the Farm Input by id, or by name when nothing was
    # remembered; both None means none at all.
    input_id: str | None
    input_name: str | None
    amount: float | None
    unit: str | None


@dataclass(frozen=True)
class _Held:
    """One Field's share of a line of Cropstar's log."""

    line: int
    field_number: int


def check_crop_production_log(
    log: CropLog, journal: dict[str, Any], assignments: Assignments
) -> list[Finding]:
    """`journal`: the crop production log as `GET …/harvest-years/{year}/crop-log` returns it."""
    year = log.harvest_year
    lines: list[dict[str, Any]] = journal["lines"]
    findings: list[Finding] = []
    expected: list[_Expected] = []
    for entry in log.entries:
        mapped = _expect(entry, assignments)
        if isinstance(mapped, str):
            findings.append(Finding(year, Severity.CHECK, f"{_entry_text(entry)}: {mapped}"))
        else:
            expected += mapped
    # Equal entries from several Tasks share a line, so a line covers as many as it has Tasks.
    capacity = {
        _Held(i, n): len(line["tasks"])
        for i, line in enumerate(lines)
        for n in {p["field_number"] for p in line["plots"]}
    }
    missing: dict[int, list[_Expected]] = defaultdict(list)
    for share in expected:
        held = next(
            (
                h
                for h, left in capacity.items()
                if left
                and h.field_number == share.field_number
                and not _differences(share, lines[h.line])
            ),
            None,
        )
        if held is None:
            missing[share.entry.row].append(share)
        else:
            capacity[held] -= 1
    complete = len({s.entry.row for s in expected} - missing.keys())
    total = len(log.entries)
    findings.insert(
        0,
        Finding(
            year,
            Severity.OK if complete == total else Severity.CHECK,
            f"{complete} von {total} farmdok-Einträgen stehen gleich im Cropstar-Journal",
        ),
    )
    for shares in missing.values():
        findings.append(Finding(year, Severity.MISMATCH, _missing_text(shares, lines)))
    used = {h for h, left in capacity.items() if left < len(lines[h.line]["tasks"])}
    extra: dict[int, list[int]] = defaultdict(list)
    for held in capacity:
        if held not in used:
            extra[held.line].append(held.field_number)
    for index, fields in sorted(extra.items()):
        line = lines[index]
        recorded = all(t["imported"] is None for t in line["tasks"])
        findings.append(
            Finding(
                year,
                Severity.CHECK if recorded else Severity.MISMATCH,
                f"Cropstar-Journal {_line_text(line)}, Feldstück "
                f"{', '.join(map(str, sorted(fields)))}: nicht im farmdok-Journal"
                + (" (in Cropstar erfasst)" if recorded else ""),
            )
        )
    return findings


def _expect(entry: CropLogEntry, assignments: Assignments) -> list[_Expected] | str:
    """The entry's shares, or why it has none."""
    if entry.activity in assignments.activities:
        operation_type = assignments.activities[entry.activity]
        if operation_type is None:
            return "beim Import übersprungen (gemerkte Antwort)"
        detail = None
    else:
        known = known_activity(entry.activity)
        if known is None:
            return "Tätigkeit ohne Zuordnung"
        operation_type, detail = known
    land_use = assignments.crops.get(entry.crop) or (crops.land_use(entry.crop) or (None,))[0]
    input_id = input_name = None
    if operation_type in INPUT_KINDS and entry.product:
        if entry.product in assignments.products:
            input_id = assignments.products[entry.product]
        else:
            input_name = entry.product
    amount, unit = recorded_amount(entry, operation_type)
    return [
        _Expected(
            entry, number, land_use, operation_type, detail, input_id, input_name, amount, unit
        )
        for number in entry.field_numbers
    ]


def _differences(share: _Expected, line: dict[str, Any]) -> list[str]:
    """What keeps `line` from standing for `share`; empty when it does."""
    if line["performed_on"] != share.entry.performed_on.isoformat():
        return ["Datum"]
    if line["operation_type"] != share.operation_type:
        return ["Tätigkeit"]
    found = []
    if share.land_use_code is not None and line["land_use_code"] != share.land_use_code:
        found.append("Kultur")
    if share.detail is not None and line["detail"] != share.detail:
        found.append("Tätigkeit")
    if share.operation_type in INPUT_KINDS:
        held = line["farm_input"]
        if share.input_name is not None:
            fits = held is not None and _same_name(held["name"], share.input_name)
        else:
            fits = (held and held["id"]) == share.input_id
        if not fits:
            found.append("Produkt")
    if share.unit != line["unit"] or not _same_amount(share.amount, line["amount"]):
        found.append("Menge")
    return found


def _same_name(a: str, b: str) -> bool:
    return " ".join(a.split()).casefold() == " ".join(b.split()).casefold()


def _same_amount(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return a is b
    return math.isclose(a, b, rel_tol=_AMOUNT_TOLERANCE)


def _missing_text(shares: list[_Expected], lines: list[dict[str, Any]]) -> str:
    entry = shares[0].entry
    fields = ", ".join(str(s.field_number) for s in shares)
    text = f"{_entry_text(entry)}, Feldstück {fields}: fehlt im Cropstar-Journal"
    # The closest line on the same day and Field, to show what differs.
    for share in shares:
        for line in lines:
            differences = _differences(share, line)
            same_field = share.field_number in {p["field_number"] for p in line["plots"]}
            if same_field and differences and differences[0] not in ("Datum", "Tätigkeit"):
                return f"{text}; ähnlich {_line_text(line)}, anders: {', '.join(differences)}"
    return text


def _entry_text(entry: CropLogEntry) -> str:
    product = f", {entry.product}" if entry.product else ""
    amount = (
        f" {entry.amount.normalize():f} {entry.unit or ''}".rstrip()
        if entry.amount is not None
        else ""
    )
    return (
        f"farmdok Zeile {entry.row}, {entry.performed_on:%d.%m.%Y} {entry.activity}, "
        f"{entry.crop}{product}{amount}"
    )


def _line_text(line: dict[str, Any]) -> str:
    day = date.fromisoformat(line["performed_on"]) if line["performed_on"] else None
    plots = ", ".join(f"{p['field_number']}.{p['number']}" for p in line["plots"])
    kind = _TYPE_NAMES.get(line["operation_type"], line["operation_type"])
    detail = f" ({line['detail']})" if line["detail"] else ""
    product = f", {line['farm_input']['name']}" if line["farm_input"] else ""
    amount = (
        f" {line['amount']:g} {_UNIT_NAMES.get(line['unit'], line['unit'])}"
        if line["amount"] is not None
        else ""
    )
    return (
        f"„{f'{day:%d.%m.%Y}' if day else '-'} {plots} {line['land_use_name']} "
        f"{kind}{detail}{product}{amount}“"
    )


def _matches(
    task: dict[str, Any], activity: str, performed_on: date, fields: tuple[int, ...]
) -> bool:
    operations = task.get("operations") or []
    return (
        task["title"] == activity[:200]
        and bool(operations)
        and all(o["performed_on"] == performed_on.isoformat() for o in operations)
        and all(o["plot"]["field_number"] in fields for o in operations)
    )


def _plots(state: YearState) -> dict[tuple[int, int], dict[str, Any]]:
    return {(p["field"]["number"], p["number"]): p for p in state.plots}


def _area_ha(geojson: dict[str, Any]) -> float:
    """Roughly, from WGS84: within a fraction of a percent for a farm's Plots."""
    geometry = shape(geojson)
    scale = np.array([111_320 * math.cos(math.radians(geometry.centroid.y)), 110_574])
    return float(shapely.transform(geometry, lambda xy: xy * scale).area) / 10_000


def _compare_plots(
    year: int,
    declared: dict[tuple[int, int], Decimal],
    held: dict[tuple[int, int], dict[str, Any]],
    source: str,
) -> list[Finding]:
    """`source` says where the reference is, e.g. "im eAMA-Export"."""
    findings = []
    only_declared = sorted(declared.keys() - held.keys())
    only_held = sorted(held.keys() - declared.keys())
    if only_declared:
        findings.append(
            Finding(
                year,
                Severity.MISMATCH,
                f"{source[0].upper()}{source[1:]}, nicht in Cropstar: {_keys(only_declared)}",
            )
        )
    if only_held:
        findings.append(
            Finding(year, Severity.MISMATCH, f"In Cropstar, nicht {source}: {_keys(only_held)}")
        )
    areas = {k: Decimal(str(held[k]["declared_area_ha"])).quantize(_HA) for k in held}
    area_differences = [
        f"{k[0]}.{k[1]} ({declared[k]} statt {areas[k]} ha)"
        for k in sorted(declared.keys() & held.keys())
        if areas[k] != declared[k].quantize(_HA)
    ]
    if area_differences:
        findings.append(
            Finding(year, Severity.MISMATCH, f"Fläche weicht ab: {', '.join(area_differences)}")
        )
    if not (only_declared or only_held or area_differences):
        total = sum(declared.values(), Decimal(0))
        findings.append(
            Finding(
                year,
                Severity.OK,
                f"{len(declared)} Schläge, {total.quantize(_HA)} ha, wie {source}",
            )
        )
    return findings


def _keys(keys: Sequence[tuple[int, int]]) -> str:
    return ", ".join(f"{field}.{plot}" for field, plot in keys)
