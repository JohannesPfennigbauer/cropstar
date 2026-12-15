"""Checking Cropstar's fertiliser report against farmdok's two reports of the same Harvest Year.

- **Field balance** (_Schlagbezogene Bilanzierung_): each farmdok row is matched to a Plot by
  Field number and area (by crop where that is not unique), and every column is compared:
  yield, moisture, crude protein, removal per t, carry-over, predecessor credit, applied N,
  supply, removal and balance, per ha and per Plot. farmdok prints 0 where it knows nothing.
- **Whole farm** (_Gesamtbetriebliche Düngerplanung (Ist-Werte)_): area, rotation, manure N ab
  Lager by category with intake and the 170 kg ratio, field-applied and annually effective N,
  the caps per crop and the farm-wide comparison, figure by figure.

A difference is explained when Cropstar's report names a deviation that causes it (e.g. soy
under ÖPUL 16 with its N demand), or when farmdok shows a section Cropstar leaves out by
decision (phosphorus, storage). Everything else is a mismatch.

Pure: the parsed farmdok reports and the fertiliser report as the HTTP API returns it in, a
list of findings out.
"""

from collections.abc import Callable
from decimal import Decimal
from typing import Any

from cropstar_api.farmdok import crops
from cropstar_api.farmdok.balance_report import BalanceReport, BalanceRow
from cropstar_api.farmdok.whole_farm_report import CATEGORIES, WholeFarmReport
from cropstar_api.fertilisation_rules import VARIANT_CROPS, Value, rules_for
from cropstar_api.reference_check import Finding, Severity

# kg N: Cropstar rounds to 0.01, farmdok's whole-farm report to 0.1.
_KG_TOLERANCE = Decimal("0.06")
_PRINTED_TOLERANCE = Decimal("0.051")
# Areas: farmdok's own field list against the Declared Areas.
_AREA_TOLERANCE = Decimal("0.0011")
# A Plot whose area differs by more than this share is another Plot.
_AREA_SHARE = Decimal("0.05")
_PER_PLOT = {"supply_plot", "removal_plot", "balance_plot"}
_AREA_REASON = "Fläche laut eAMA statt farmdok-Feldstücksliste, Werte je ha stimmen"

_DEVIATIONS = {
    "oepul16_demand": "ÖPUL 16: Körnerleguminosen und Ackerfutter mit dem N-Bedarf statt Ertrag "
    "x Entzugsfaktor bilanziert (AMA-Informationsblatt GWA 4.3); farmdok rechnet 55 kg N/t",
}
# Columns a deviation changes.
_DEVIATION_COLUMNS = {
    "oepul16_demand": {"removal_factor", "removal", "balance", "removal_plot", "balance_plot"},
}
_COLUMNS = {
    "yield_t": "Ertrag",
    "moisture": "Feuchte",
    "protein": "RP",
    "removal_factor": "N-Entzug je t",
    "carry": "Saldo Vf.",
    "credit": "Vorfrucht",
    "applied": "Einsatz",
    "supply": "Zufuhr",
    "removal": "Entzug",
    "balance": "Saldo",
    "supply_plot": "Zufuhr je Schlag",
    "removal_plot": "Entzug je Schlag",
    "balance_plot": "Saldo je Schlag",
}
_LEVELS = {"niedrig": "low", "mittel": "medium", "hoch": "high1", "hoch 1": "high1",
           "hoch1": "high1", "hoch 2": "high2", "hoch2": "high2", "hoch 3": "high3",
           "hoch3": "high3"}  # fmt: skip
_LEVEL_NAMES = {"low": "niedrig", "medium": "mittel", "high1": "hoch 1", "high2": "hoch 2",
                "high3": "hoch 3"}  # fmt: skip
_OMITTED = (
    "Phosphorbilanz und Lagerraumbedarf von Cropstar bewusst nicht ausgewiesen: für einen "
    "Bio-Ackerbaubetrieb ohne Tierhaltung keine Rechtsgrundlage (PRD M2, Further decisions)"
)


# ── Field balance ───────────────────────────────────────────────────────────


def check_field_balance(farmdok: BalanceReport, report: dict[str, Any]) -> list[Finding]:
    year = farmdok.harvest_year
    rows = list(report["rows"])
    findings: list[Finding] = []
    matched = 0
    for farmdok_row in farmdok.rows:
        row = _plot_of(farmdok_row, rows)
        where = _where(farmdok_row)
        if row is None:
            if all(v == 0 for v in farmdok_row.figures.values()):
                findings.append(Finding(year, Severity.CHECK, f"{where}: in Cropstar kein Schlag"))
            else:
                findings.append(
                    Finding(year, Severity.MISMATCH, f"{where}: in Cropstar kein Schlag")
                )
            continue
        rows.remove(row)
        differences = _row_differences(farmdok_row, row)
        if not differences:
            matched += 1
            continue
        columns = {c for c, _ in differences}
        kinds = {d["kind"] for d in row["deviations"]}
        explained = [
            _DEVIATIONS.get(k, k)
            for k in kinds
            if columns - {"area"} <= _DEVIATION_COLUMNS.get(k, set())
        ]
        if "area" in columns and (explained or columns == {"area"}):
            explained.append(_AREA_REASON)
        elif columns == {"area"}:
            explained = []
        text = "; ".join(t for _, t in differences)
        if explained:
            reasons = "; ".join(explained)
            findings.append(Finding(year, Severity.EXPLAINED, f"{where}: {text} — {reasons}"))
        else:
            findings.append(Finding(year, Severity.MISMATCH, f"{where}: {text}"))
    findings.insert(
        0,
        Finding(
            year,
            Severity.OK,
            f"Schlagbilanz: {matched} von {len(farmdok.rows)} farmdok-Zeilen stimmen überein",
        ),
    )
    for row in rows:
        plot = row["plot"]
        severity = Severity.CHECK if row["excluded"] else Severity.MISMATCH
        findings.append(
            Finding(
                year,
                severity,
                f"Schlag {plot['field_number']}.{plot['number']} {plot['land_use_name']}: "
                "nicht in farmdoks Schlagbilanz",
            )
        )
    return findings


def _plot_of(farmdok_row: BalanceRow, rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """By Field number and area; where areas differ (eAMA against farmdok's field list), by
    Field number and crop, then by the nearest area in the Field."""
    in_field = [r for r in rows if r["plot"]["field_number"] == farmdok_row.field_number]
    code = (crops.land_use(farmdok_row.crop) or ("", ""))[0]
    same_area = [r for r in in_field if _area_gap(farmdok_row, r) <= _AREA_TOLERANCE]
    if len(same_area) == 1:
        return same_area[0]
    same_crop = [r for r in same_area or in_field if r["plot"]["land_use_code"] == code]
    if len(same_crop) == 1:
        return same_crop[0]
    pool = same_crop or same_area or in_field
    near = [r for r in pool if _area_gap(farmdok_row, r) <= farmdok_row.area_ha * _AREA_SHARE]
    return min(near, key=lambda r: _area_gap(farmdok_row, r)) if near else None


def _area_gap(farmdok_row: BalanceRow, row: dict[str, Any]) -> Decimal:
    return abs(_d(row["plot"]["declared_area_ha"]) - farmdok_row.area_ha)


def _row_differences(farmdok_row: BalanceRow, row: dict[str, Any]) -> list[tuple[str, str]]:
    ours = _cropstar_figures(row)
    differences = []
    skipped = set()
    # Crops balanced against their cap have no factor; farmdok's is the cap divided by the yield.
    if row["removal_detail"]["basis"] not in ("factor", "matrix"):
        skipped.add("removal_factor")
    if _area_gap(farmdok_row, row) > _AREA_TOLERANCE:
        skipped |= _PER_PLOT
        area = _d(row["plot"]["declared_area_ha"])
        differences.append(
            ("area", f"Fläche farmdok {_n(farmdok_row.area_ha, 4)} ↔ Cropstar {_n(area, 4)} ha")
        )
    for column, label in _COLUMNS.items():
        if column in skipped:
            continue
        theirs = farmdok_row.figures[column]
        mine = ours.get(column)
        if mine is None:
            if theirs != 0 and not row["excluded"]:
                missing = ", ".join(dict.fromkeys(m["what"] for m in row["missing"]))
                differences.append(
                    (column, f"{label} {_n(theirs)} ↔ nicht beurteilbar ({missing or '-'})")
                )
            continue
        if abs(mine - theirs) > _KG_TOLERANCE:
            differences.append((column, f"{label} farmdok {_n(theirs)} ↔ Cropstar {_n(mine)}"))
    return differences


def _cropstar_figures(row: dict[str, Any]) -> dict[str, Decimal | None]:
    """Cropstar's figures in farmdok's columns and signs; None where it cannot assess."""
    area = _d(row["plot"]["declared_area_ha"])
    if row["excluded"]:
        spread = _d(row["applied"]["value"]) if row["applied"]["value"] is not None else Decimal(0)
        zero = Decimal(0)
        return {
            "yield_t": zero, "moisture": zero, "protein": zero, "removal_factor": zero,
            "carry": zero, "credit": zero, "applied": spread, "supply": spread,
            "removal": zero, "balance": spread, "supply_plot": spread * area,
            "removal_plot": zero, "balance_plot": spread * area,
        }  # fmt: skip

    def value(name: str) -> Decimal | None:
        figure = row[name]["value"]
        return None if figure is None else _d(figure)

    def given(name: str) -> Decimal:
        return Decimal(0) if row[name] is None else _d(row[name])

    yield_t = given("yield_t_per_ha")
    carry, credit, applied = value("carry"), value("credit"), value("applied")
    removal = value("removal")
    supply = (
        carry + credit + applied
        if carry is not None and credit is not None and applied is not None
        else None
    )
    factor = row["removal_detail"]["factor_kg_n_per_t"]
    if factor is not None:
        removal_factor: Decimal | None = _d(factor)
    elif removal is not None and yield_t > 0:
        removal_factor = removal / yield_t
    else:
        removal_factor = Decimal(0) if removal is not None else None
    balance = value("balance_per_ha")
    return {
        "yield_t": yield_t,
        "moisture": given("moisture_percent"),
        "protein": given("crude_protein_percent"),
        "removal_factor": removal_factor,
        "carry": carry,
        "credit": credit,
        "applied": applied,
        "supply": supply,
        "removal": None if removal is None else -removal,
        "balance": balance,
        "supply_plot": None if supply is None else supply * area,
        "removal_plot": None if removal is None else -removal * area,
        "balance_plot": value("balance_per_plot"),
    }


def _where(row: BalanceRow) -> str:
    name = f" {row.field_name}" if row.field_name else ""
    return f"FS {row.field_number}{name}, {row.crop}, {_n(row.area_ha, 4)} ha (Zeile {row.line})"


# ── Whole farm ──────────────────────────────────────────────────────────────


def check_whole_farm(farmdok: WholeFarmReport, report: dict[str, Any]) -> list[Finding]:
    year = farmdok.harvest_year
    ours = report["whole_farm"]
    settings = report["settings"]
    lines = {line["category"]: line for line in ours["lines"]}
    matched: list[str] = []
    findings: list[Finding] = []

    def compare(
        label: str, theirs: Decimal | None, mine: Any, tolerance: Decimal = _PRINTED_TOLERANCE
    ) -> None:
        if theirs is None:
            return
        if mine is None:
            findings.append(
                Finding(
                    year,
                    Severity.MISMATCH,
                    f"{label}: farmdok {_n(theirs)} ↔ Cropstar nicht beurteilbar",
                )
            )
            return
        value = _d(mine)
        if abs(value - theirs) <= tolerance:
            matched.append(label)
        else:
            findings.append(
                Finding(
                    year, Severity.MISMATCH, f"{label}: farmdok {_n(theirs)} ↔ Cropstar {_n(value)}"
                )
            )

    def line_figure(category: str, key: str) -> Decimal:
        line = lines.get(category)
        return _d(line[key]) if line else Decimal(0)

    compare("Landwirtschaftliche Nutzfläche (ha)", farmdok.area_ha, ours["area_ha"])
    if farmdok.n_consuming_rotation is not None:
        mine = settings["n_consuming_rotation"]
        if mine == farmdok.n_consuming_rotation:
            matched.append("Stickstoffzehrende Fruchtfolge")
        else:
            findings.append(
                Finding(
                    year,
                    Severity.MISMATCH,
                    f"Stickstoffzehrende Fruchtfolge: farmdok {_yes(farmdok.n_consuming_rotation)} "
                    f"↔ Cropstar {_yes(mine)}",
                )
            )
    compare("N-Anfall aus Tierhaltung", farmdok.animal_n, ours["animal_n"]["kg"])
    compare("Wirtschaftsdüngerabgabe", farmdok.given_away, 0)
    compare("Wirtschaftsdüngerzugang (Vertrag)", farmdok.taken_over, ours["taken_over"]["kg"])
    for category in CATEGORIES:
        theirs = farmdok.ab_lager.get(category)
        if theirs or category in lines:
            compare(f"Ab Lager {_category(category)}", theirs, line_figure(category, "ab_lager"))
    compare(
        "Stickstoff-Anfall ab Lager gesamt", farmdok.ab_lager.get("total"), ours["manure"]["kg"]
    )
    compare(
        "Wirtschaftsdünger je ha (170 kg)", farmdok.manure_per_ha, ours["napv_manure"]["per_ha"]
    )
    for category in CATEGORIES:
        theirs = farmdok.field_applied_organic.get(category)
        if theirs or category in lines:
            compare(
                f"Feldfallend {_category(category)}", theirs, line_figure(category, "field_applied")
            )
    compare("Mineralischer Stickstoff", farmdok.mineral, line_figure("mineral", "field_applied"))
    compare("Feldfallender Stickstoff gesamt", farmdok.field_applied, ours["field_applied"]["kg"])
    compare("Feldfallend je ha (175/210 kg)", farmdok.field_applied_per_ha, ours["wrg"]["per_ha"])
    for category in CATEGORIES:
        theirs = farmdok.effective_organic.get(category)
        if theirs or category in lines:
            compare(
                f"Jahreswirksam {_category(category)}", theirs, line_figure(category, "effective")
            )
    compare(
        "Jahreswirksam Mineraldünger",
        farmdok.mineral_effective,
        line_figure("mineral", "effective"),
    )
    compare("Jahreswirksamer Stickstoff gesamt", farmdok.effective, ours["effective"]["kg"])

    findings += _crop_findings(farmdok, ours["crops"], matched)

    demand = ours["demand"]
    compare("Kulturbezogene Obergrenzen gesamt", farmdok.caps_kg, demand["caps_kg"])
    compare("Anteiliger N-Saldo aus der Vorfrucht gesamt", farmdok.carry_kg, demand["carry_kg"])
    compare("Nachlieferung aus der Vorfrucht gesamt", farmdok.credit_kg, demand["credit_kg"])
    compare("Stickstoff-Bedarf abzüglich Vorfrucht", farmdok.demand_kg, demand["demand_kg"])
    compare("Saldo jahreswirksam minus Bedarf", farmdok.farm_balance_kg, demand["balance_kg"])

    if farmdok.phosphorus or farmdok.storage:
        findings.append(Finding(year, Severity.EXPLAINED, _OMITTED))
    findings.insert(
        0,
        Finding(
            year,
            Severity.OK,
            f"Gesamtbetrieb: {len(matched)} Kennzahlen stimmen überein ({', '.join(matched)})",
        ),
    )
    return findings


def _crop_findings(
    farmdok: WholeFarmReport, crops_out: list[dict[str, Any]], matched: list[str]
) -> list[Finding]:
    year = farmdok.harvest_year
    remaining = list(crops_out)
    findings = []
    for theirs in farmdok.crops:
        keys = _crop_keys(theirs.crop, year)
        candidates = [c for c in remaining if keys is None or c["crop_key"] in keys]
        if not candidates:
            findings.append(
                Finding(
                    year, Severity.MISMATCH, f"Obergrenze {theirs.crop}: in Cropstar keine Kultur"
                )
            )
            continue
        mine = min(candidates, key=lambda c: abs(_d(c["area_ha"]) - theirs.area_ha))
        remaining.remove(mine)
        level = _LEVELS.get(theirs.yield_level or "")
        area = _d(mine["area_ha"])
        allowed = None if mine["allowed_kg"] is None or area == 0 else _d(mine["allowed_kg"]) / area
        differences = []
        if level != mine["yield_level"]:
            differences.append(
                f"Ertragslage farmdok {theirs.yield_level or '-'} ↔ Cropstar "
                f"{_LEVEL_NAMES.get(mine['yield_level'], '-')}"
            )
        per_ha: list[tuple[str, Decimal, Any]] = [
            ("Obergrenze", theirs.cap, mine["cap"]),
            ("Saldo Vf.", theirs.carry, mine["carry"]),
            ("Vorfrucht", theirs.credit, mine["credit"]),
            ("Summe je ha", theirs.allowed, allowed),
        ]
        for label, a, b in per_ha:
            if b is None:
                differences.append(f"{label} farmdok {_n(a)} ↔ Cropstar nicht beurteilbar")
            elif abs(_d(b) - a) > Decimal("0.1"):
                differences.append(f"{label} farmdok {_n(a)} ↔ Cropstar {_n(_d(b))}")
        name = f"Obergrenze {theirs.crop} ({mine['label']})"
        if differences:
            findings.append(Finding(year, Severity.MISMATCH, f"{name}: {'; '.join(differences)}"))
        elif abs(area - theirs.area_ha) > Decimal("0.001"):
            findings.append(
                Finding(
                    year,
                    Severity.EXPLAINED,
                    f"{name}: Fläche farmdok {_n(theirs.area_ha, 4)} ↔ Cropstar {_n(area, 4)} ha, "
                    f"Summe {_n(theirs.allowed_kg)} ↔ {_n(_d(mine['allowed_kg']))} kg N — "
                    f"{_AREA_REASON}",
                )
            )
        else:
            matched.append(f"Obergrenze {theirs.crop}")
    for mine in remaining:
        allowed = mine["allowed_kg"]
        if allowed is not None and _d(allowed) == 0:
            findings.append(
                Finding(
                    year,
                    Severity.EXPLAINED,
                    f"Obergrenze {mine['label']} ({_n(_d(mine['area_ha']), 2)} ha): bei farmdok "
                    "nicht gelistet, in Cropstar 0 kg N — ändert keine Summe",
                )
            )
        else:
            total = "nicht beurteilbar" if allowed is None else f"{_n(_d(allowed))} kg N"
            findings.append(
                Finding(
                    year,
                    Severity.MISMATCH,
                    f"Obergrenze {mine['label']} ({_n(_d(mine['area_ha']), 2)} ha, {total}): "
                    "bei farmdok nicht gelistet",
                )
            )
    return findings


def _crop_keys(name: str, year: int) -> set[str] | None:
    """The NAPV crops a farmdok crop name can be; None when it cannot be told."""
    code = crops.land_use(name)
    if code is None:
        return None
    land_use = rules_for(year).land_use(code[0])
    if not isinstance(land_use, Value):
        return None
    if land_use.value.crop is not None:
        return {land_use.value.crop.key}
    if land_use.value.variant is not None:
        options = set(VARIANT_CROPS[land_use.value.variant])
        named = {key for key in options if _names_variant(name, key)}
        return named or options
    return None


def _names_variant(name: str, key: str) -> bool:
    lowered = name.casefold()
    checks: dict[str, Callable[[str], bool]] = {
        "weizen_lt14": lambda n: "< 14" in n,
        "weizen_ge14": lambda n: "> 14" in n or ">= 14" in n or "≥ 14" in n,
        "sommerbraugerste": lambda n: "brau" in n,
        "winterbraugerste": lambda n: "brau" in n,
        "sommerfuttergerste": lambda n: "brau" not in n,
        "winterfuttergerste": lambda n: "brau" not in n,
    }
    check = checks.get(key)
    return bool(check and check(lowered))


# ── Formatting ──────────────────────────────────────────────────────────────


def _d(value: Any) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _n(value: Decimal, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _yes(value: bool | None) -> str:
    return "nicht angegeben" if value is None else "ja" if value else "nein"


def _category(category: str) -> str:
    return {
        "cattle_slurry": "Rindergülle",
        "pig_slurry": "Schweinegülle",
        "poultry_slurry": "Geflügelgülle",
        "liquid_manure": "Jauche",
        "solid_manure": "Mist",
        "rotted_manure": "Rottemist",
        "compost": "Kompost",
    }[category]
