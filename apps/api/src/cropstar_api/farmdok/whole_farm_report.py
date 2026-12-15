"""Reader for farmdok's whole-farm report (_Gesamtbetriebliche Düngerplanung (Ist-Werte)_), a PDF.

The figures are read from the PDF's text, line by line, by the labels farmdok prints:
agricultural area and N-consuming rotation (1), manure N ab Lager by category with intake and
the 170 kg ratio (2), field-applied organic N by category (3), mineral N (4), field-applied N
with the 175/210 kg ratio (5), annually effective N (6), caps per crop and their totals (7, 7b,
9) and the farm-wide balance; phosphorus (10) and storage (11) only as being there. Rows whose
empty cells farmdok leaves out (e.g. intake) are read for their total only.

Pure: file content in, a `WholeFarmReport` out, or `FarmdokError`.
"""

import io
import re
from dataclasses import dataclass, field
from decimal import Decimal

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from cropstar_api.farmdok.report import FarmdokError, Problem, ProblemCode

_TITLE = "Gesamtbetriebliche Düngerplanung (Ist-Werte)"
# The manure columns of sections 2, 3 and 6, in farmdok's order; the last is the sum.
CATEGORIES = (
    "cattle_slurry",
    "pig_slurry",
    "poultry_slurry",
    "liquid_manure",
    "solid_manure",
    "rotted_manure",
    "compost",
)
_NUMBER = r"-?\d{1,3}(?:\.\d{3})*,\d+"
_LEVEL = r"niedrig|mittel|hoch ?\d?"
_CROP_ROW = re.compile(
    rf"^(?P<crop>.+?) (?P<area>{_NUMBER})(?: (?P<level>{_LEVEL}))?"
    rf"(?P<figures>(?: {_NUMBER}){{6}})$"
)
_RATIO = re.compile(rf"^({_NUMBER}) : ({_NUMBER}) = ({_NUMBER})")
_BALANCE = re.compile(rf"^({_NUMBER}) - ({_NUMBER}) = ({_NUMBER})")


@dataclass(frozen=True)
class CropCap:
    crop: str
    area_ha: Decimal
    yield_level: str | None
    # kg N per ha: cap, carry-over, predecessor credit, irrigation, cap less those; kg in total.
    cap: Decimal
    carry: Decimal
    credit: Decimal
    irrigation: Decimal
    allowed: Decimal
    allowed_kg: Decimal


@dataclass(frozen=True)
class WholeFarmReport:
    harvest_year: int
    area_ha: Decimal | None = None
    n_consuming_rotation: bool | None = None
    # kg N by category (CATEGORIES) and "total".
    ab_lager: dict[str, Decimal] = field(default_factory=dict)
    animal_n: Decimal | None = None
    given_away: Decimal | None = None
    taken_over: Decimal | None = None
    manure_per_ha: Decimal | None = None
    field_applied_organic: dict[str, Decimal] = field(default_factory=dict)
    mineral: Decimal | None = None
    field_applied: Decimal | None = None
    field_applied_per_ha: Decimal | None = None
    effective_organic: dict[str, Decimal] = field(default_factory=dict)
    mineral_effective: Decimal | None = None
    effective: Decimal | None = None
    crops: tuple[CropCap, ...] = ()
    caps_kg: Decimal | None = None
    carry_kg: Decimal | None = None
    credit_kg: Decimal | None = None
    irrigation_kg: Decimal | None = None
    demand_kg: Decimal | None = None
    farm_balance_kg: Decimal | None = None
    phosphorus: bool = False
    storage: bool = False


def read_whole_farm_report(content: bytes) -> WholeFarmReport:
    try:
        pages = PdfReader(io.BytesIO(content)).pages
        text = "\n".join(page.extract_text() or "" for page in pages)
    except (PdfReadError, ValueError, OSError) as error:
        problem = Problem(ProblemCode.UNREADABLE_FILE, detail=str(error)[:200])
        raise FarmdokError([problem]) from None
    return parse_whole_farm_text(text)


def parse_whole_farm_text(text: str) -> WholeFarmReport:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    lines = [line for line in lines if line]
    if not lines or not any(line.startswith(_TITLE) for line in lines[:3]):
        raise FarmdokError([Problem(ProblemCode.NOT_A_WHOLE_FARM_REPORT)])
    year = _harvest_year(lines)
    if year is None:
        raise FarmdokError([Problem(ProblemCode.NOT_A_WHOLE_FARM_REPORT)])

    values: dict[str, object] = {}
    crops: list[CropCap] = []
    ratios: list[Decimal] = []
    section = ""
    for line in lines:
        if line.startswith("2) "):
            section = "manure"
        elif line.startswith("3) "):
            section = "field"
        elif line.startswith("6) "):
            section = "effective"
        elif line.startswith("7) "):
            section = "crops"
        elif line.startswith("7b) "):
            section = "summary"
        elif line.startswith("10) "):
            values["phosphorus"] = True
            section = "phosphorus"
        elif line.startswith("11) "):
            values["storage"] = True
            section = "storage"

        if line.startswith("1 a) Landwirtschaftliche Nutzfläche"):
            values["area_ha"] = _last(line)
        elif line.startswith("1 b) Fruchtfolge ist stickstoffzehrend"):
            values["n_consuming_rotation"] = line.rsplit(" ", 1)[-1].casefold() == "ja"
        elif line.startswith("N-Anfall ab Lager aus Tierhaltung"):
            values["animal_n"] = _last(line)
        elif line.startswith("- Wirtschaftsdüngerabgabe"):
            values["given_away"] = _last(line)
        elif line.startswith("+ Wirtschaftsdüngerzugang"):
            values["taken_over"] = _last(line)
        elif line.startswith("= Stickstoff-Anfall ab Lager") and section == "manure":
            values["ab_lager"] = _by_category(line)
        elif line.startswith("= Feldfallender organischer Stickstoff in kg"):
            values["field_applied_organic"] = _by_category(line)
        elif line.startswith("= Mineralischer Stickstoff in kg"):
            values["mineral"] = _last(line)
        elif line.startswith("= Feldfallender Stickstoff in kg"):
            values["field_applied"] = _last(line)
        elif line.startswith("= Jahreswirksamer organischer Stickstoff in kg"):
            values["effective_organic"] = _by_category(line)
        elif line.startswith("+ Mineraldünger in kg"):
            values["mineral_effective"] = _last(line)
        elif line.startswith("= Jahreswirksamer Stickstoff in kg"):
            values["effective"] = _last(line)
        elif section == "crops" and not line.startswith("Gesamt (in kg)"):
            match = _CROP_ROW.match(line)
            if match:
                crops.append(_crop(match))
        elif line.startswith("Kulturbezogene Stickstoff-Obergrenze"):
            values["caps_kg"] = _first(line)
        elif line.startswith("- Anteiliger N-Saldo"):
            values["carry_kg"] = _first(line)
        elif line.startswith("- 8) Stickstoffnachlieferung"):
            values["credit_kg"] = _first(line)
        elif line.startswith("- Sickstoffmenge") or line.startswith("- Stickstoffmenge"):
            values["irrigation_kg"] = _first(line)
        elif line.startswith("= 9) Maximaler gesamtbetrieblicher"):
            values["demand_kg"] = _first(line)
        elif section == "summary" and (balance := _BALANCE.match(line)):
            values["farm_balance_kg"] = _decimal(balance.group(3))
        elif section in ("manure", "field") and (ratio := _RATIO.match(line)):
            ratios.append(_decimal(ratio.group(3)))

    if ratios:
        values["manure_per_ha"] = ratios[0]
    if len(ratios) > 1:
        values["field_applied_per_ha"] = ratios[1]
    # farmdok prints the credit as a deduction, with a minus sign.
    if isinstance(values.get("credit_kg"), Decimal):
        values["credit_kg"] = abs(values["credit_kg"])  # type: ignore[arg-type]
    return WholeFarmReport(harvest_year=year, crops=tuple(crops), **values)  # type: ignore[arg-type]


def _harvest_year(lines: list[str]) -> int | None:
    for i, line in enumerate(lines[:10]):
        if line.endswith("Erntejahr") and i + 1 < len(lines):
            found = re.search(r"(\d{4})$", lines[i + 1])
            return int(found.group(1)) if found else None
    return None


def _crop(match: re.Match[str]) -> CropCap:
    cap, carry, credit, irrigation, allowed, total = (
        _decimal(v) for v in match.group("figures").split()
    )
    return CropCap(
        crop=match.group("crop"),
        area_ha=_decimal(match.group("area")),
        yield_level=match.group("level"),
        cap=cap,
        carry=carry,
        credit=credit,
        irrigation=irrigation,
        allowed=allowed,
        allowed_kg=total,
    )


def _numbers(line: str) -> list[Decimal]:
    return [_decimal(n) for n in re.findall(rf"(?<![\d,.]){_NUMBER}", line)]


def _last(line: str) -> Decimal | None:
    found = _numbers(line)
    return found[-1] if found else None


def _first(line: str) -> Decimal | None:
    found = _numbers(line)
    return found[0] if found else None


def _by_category(line: str) -> dict[str, Decimal]:
    found = _numbers(line)
    if len(found) < len(CATEGORIES) + 1:
        return {"total": found[-1]} if found else {}
    figures = found[-(len(CATEGORIES) + 1) :]
    return {**dict(zip(CATEGORIES, figures, strict=False)), "total": figures[-1]}


def _decimal(value: str) -> Decimal:
    return Decimal(value.replace(".", "").replace(",", "."))
