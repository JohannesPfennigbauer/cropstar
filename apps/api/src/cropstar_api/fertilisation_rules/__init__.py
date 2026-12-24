"""Fertilisation Rules: the legal values the fertiliser report applies, by Harvest Year.

The values live in the CSV files of this package, each row with the Harvest Years it is valid
for (`valid_from`/`valid_to`, inclusive) and its source (an id of `sources.csv` plus the place
within it). Changing a value when the law changes is a data change that shows up in review,
never a code change. `rules_for(year)` gives the rules of one Harvest Year.

Every lookup answers with a `Value` that carries its citation, or with an `Unknown` that says
why there is no value. Nothing is guessed: a missing input, a crop the law does not list or a
year outside every row's validity is `Unknown`, never 0.

Two rules the tables leave open are fixed here and named in every result that uses them:

- **Yield bands** (Ertragslagen, NAPV Anlage 3 Abschn. I): the low band ends below its bound
  ("< 5"), the middle bands include their upper bound ("5-6"), the highest band is open
  ("> 9"). A yield of 6 t is therefore "mittel", 6.01 t "hoch 1".
- **Removal tables by crude protein and moisture** (Abschn. V Tab. 2): the nearest cell,
  clamped to the table's range, halves rounded up (12.5 % moisture → 13 %; 10.5 % crude
  protein for wheat → 11 %, the table's first row).

Pure: no database, no Farm.
"""

import csv
import enum
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from importlib.resources import files

from cropstar_api.models import FertiliserCategory


class YieldLevel(enum.StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH1 = "high1"
    HIGH2 = "high2"
    HIGH3 = "high3"


class AreaType(enum.StrEnum):
    # NAPV Anlage 3 Abschn. I Tab. 1.
    STANDARD = "standard"
    # Tab. 2: arable land in the areas of Anlage 5.
    ANLAGE5 = "anlage5"


class Removal(enum.StrEnum):
    FACTOR = "factor"
    WHEAT_MATRIX = "wheat_matrix"
    MALTING_BARLEY_MATRIX = "malting_barley_matrix"
    # Not in Abschn. V: the balance compares with the cap of the achieved yield level.
    CAP = "cap"


class CropKind(enum.StrEnum):
    ARABLE = "arable"
    FORAGE = "forage"
    FALLOW = "fallow"
    CATCH_CROP = "catch_crop"


class LandUseStatus(enum.StrEnum):
    CROP = "crop"
    # The crop depends on a choice Cropstar has to be told (see `Variant`).
    VARIANT = "variant"
    # The NAPV lists no cap; one has to come from the literature.
    NOT_LISTED = "not_listed"
    # Not a crop (e.g. a landscape element); not balanced.
    EXCLUDED = "excluded"


class Variant(enum.StrEnum):
    # Weizen < 14 % or ≥ 14 % crude protein.
    WHEAT_QUALITY = "wheat_quality"
    # Feed or malting barley.
    WINTER_BARLEY = "winter_barley"
    SPRING_BARLEY = "spring_barley"
    # Ackerfutter kleebetont (> 40 % legumes), gräserbetont or a pure grass stand.
    FORAGE_TYPE = "forage_type"


class Gap(enum.StrEnum):
    """Why a rule has no value."""

    OUTSIDE_VALIDITY = "outside_validity"
    NO_MAPPING = "no_mapping"
    NOT_LISTED = "not_listed"
    NO_VALUE = "no_value"
    UNKNOWN_CREDIT_CLASS = "unknown_credit_class"
    NO_FACTOR = "no_factor"


class Rule(enum.StrEnum):
    """A rule Cropstar applies where the tables leave something open (see the module doc)."""

    YIELD_BANDS = "yield_bands"
    NEAREST_CELL = "nearest_cell"


@dataclass(frozen=True)
class Source:
    id: str
    # As tooltips name it; the full citation stands in the page's source list.
    short: str
    citation: str
    url: str
    retrieved_on: str
    note: str


@dataclass(frozen=True)
class Citation:
    source: Source
    # Where in the source: paragraph, annex, table.
    ref: str
    # Remarks of the data row, e.g. a footnote or "Auslegung Cropstar".
    note: str | None = None


@dataclass(frozen=True)
class Value[T]:
    value: T
    citation: Citation
    rule: Rule | None = None


@dataclass(frozen=True)
class Unknown:
    gap: Gap


@dataclass(frozen=True)
class Crop:
    key: str
    label: str
    removal: Removal
    # The harvested product whose yield counts (a `HarvestedProduct` value).
    main_product: str
    kind: CropKind


@dataclass(frozen=True)
class LandUseRule:
    code: str
    status: LandUseStatus
    crop: Crop | None
    variant: Variant | None
    # A class of the predecessor credit table, or `luzerne_futter` / `gruenbrache` /
    # `futterleguminosen`, which need facts about the predecessor (see the field balance).
    predecessor: str


class Limit(enum.StrEnum):
    """A limit of the whole-farm report (farm_limits.csv)."""

    NAPV_MANURE = "napv_manure"
    ORGANIC_MANURE = "organic_manure"
    WRG = "wrg"
    WRG_N_CONSUMING = "wrg_n_consuming"
    ORGANIC_MINERAL_N = "organic_mineral_n"


@dataclass(frozen=True)
class FarmLimit:
    # kg N per ha agricultural area and year; None for a ban without a figure.
    kg_n_per_ha: Decimal | None
    # The fertiliser categories whose N counts.
    categories: frozenset[FertiliserCategory]


@dataclass(frozen=True)
class Factors:
    application_loss: Decimal
    annual_availability: Decimal


@dataclass(frozen=True)
class Oepul16:
    """Carry-over parameters of ÖPUL measure 16 for the year whose balance is carried."""

    carry_threshold: Decimal
    # None: the Sonderrichtlinie sets no maximum (until application year 2024).
    carry_cap: Decimal | None
    autumn_threshold: Decimal


@dataclass(frozen=True)
class MatrixCell:
    crude_protein: Decimal
    moisture: Decimal


# Which crop a variant choice gives.
VARIANT_CROPS: dict[Variant, tuple[str, ...]] = {
    Variant.WHEAT_QUALITY: ("weizen_lt14", "weizen_ge14"),
    Variant.WINTER_BARLEY: ("winterfuttergerste", "winterbraugerste"),
    Variant.SPRING_BARLEY: ("sommerfuttergerste", "sommerbraugerste"),
    Variant.FORAGE_TYPE: (
        "ackerfutter_kleebetont",
        "ackerfutter_graeserbetont",
        "ackerfutter_graeserrein",
    ),
}
# Wheat with at least this crude protein counts as "Weizen ≥ 14 % RP".
WHEAT_QUALITY_PROTEIN = Decimal(14)

_ORDER = list(YieldLevel)


class RuleSet:
    """The Fertilisation Rules of one Harvest Year."""

    def __init__(self, harvest_year: int) -> None:
        self.harvest_year = harvest_year

    def land_use(self, code: str) -> Value[LandUseRule] | Unknown:
        rows = self._rows("land_uses.csv")
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        row = next((r for r in rows if r["ama_code"] == code.strip()), None)
        if row is None:
            return Unknown(Gap.NO_MAPPING)
        crop = self.crop(row["crop"]) if row["crop"] else None
        rule = LandUseRule(
            code=row["ama_code"],
            status=LandUseStatus(row["status"]),
            crop=crop,
            variant=Variant(row["variant"]) if row["variant"] else None,
            predecessor=row["predecessor"],
        )
        return Value(rule, self._citation(row))

    def crop(self, key: str) -> Crop:
        row = _crops()[key]
        return Crop(
            key=key,
            label=row["label"],
            removal=Removal(row["removal"]),
            main_product=row["main_product"],
            kind=CropKind(row["kind"]),
        )

    def has_yield_levels(self, crop: Crop) -> bool:
        return any(r["crop"] == crop.key for r in self._rows("yield_bands.csv"))

    def yield_level(self, crop: Crop, yield_t_per_ha: Decimal) -> Value[YieldLevel] | Unknown:
        """The yield level a yield falls in (achieved Ertragslage)."""
        bands = [r for r in self._rows("yield_bands.csv") if r["crop"] == crop.key]
        if not bands:
            return self._gap("yield_bands.csv")
        bounds = {YieldLevel(r["level"]): Decimal(r["upper_t_per_ha"]) for r in bands}
        levels = [level for level in _ORDER if self._cap_row(crop, AreaType.STANDARD, level)]
        for level in levels:
            upper = bounds.get(level)
            if upper is None:
                break
            below = yield_t_per_ha < upper if level is YieldLevel.LOW else yield_t_per_ha <= upper
            if below:
                return Value(level, self._citation(bands[0]), Rule.YIELD_BANDS)
        return Value(levels[-1], self._citation(bands[0]), Rule.YIELD_BANDS)

    def medium_band(self, crop: Crop) -> Value[tuple[Decimal, Decimal]] | Unknown:
        """The yields the level "mittel" spans, t/ha."""
        bands = {
            YieldLevel(r["level"]): r
            for r in self._rows("yield_bands.csv")
            if r["crop"] == crop.key
        }
        if YieldLevel.LOW not in bands or YieldLevel.MEDIUM not in bands:
            return self._gap("yield_bands.csv")
        low, high = bands[YieldLevel.LOW], bands[YieldLevel.MEDIUM]
        return Value(
            (Decimal(low["upper_t_per_ha"]), Decimal(high["upper_t_per_ha"])),
            self._citation(high),
        )

    def cap(
        self,
        crop: Crop,
        area_type: AreaType,
        level: YieldLevel | None = None,
        *,
        conditional: bool = False,
    ) -> Value[Decimal] | Unknown:
        """The cap in kg annually effective N per ha. Crops without yield levels ignore
        `level`; `conditional` asks for footnote 1 (soy, pea and bean under its conditions)."""
        rows = self._rows("caps.csv")
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        own = [r for r in rows if r["crop"] == crop.key and r["area_type"] == area_type]
        if conditional:
            wanted = ["conditional"]
        else:
            wanted = [level, "any"] if level is not None else ["any"]
        row = next((r for key in wanted for r in own if r["level"] == key), None)
        if row is None:
            return Unknown(Gap.NO_VALUE)
        return Value(Decimal(row["cap_kg_n_per_ha"]), self._citation(row))

    def removal_factor(
        self, crop: Crop, level: YieldLevel | None, yield_t_per_ha: Decimal
    ) -> Value[Decimal] | Unknown:
        """kg N per t harvested product from Abschn. V Tab. 1."""
        rows = [r for r in self._rows("removal_factors.csv") if r["crop"] == crop.key]
        if not rows:
            return self._gap("removal_factors.csv")
        fitting = [
            r
            for r in rows
            if r["level"] in ("any", level)
            and (not r["yield_over_t_per_ha"] or yield_t_per_ha > Decimal(r["yield_over_t_per_ha"]))
        ]
        if not fitting:
            return Unknown(Gap.NO_VALUE)
        row = max(fitting, key=lambda r: Decimal(r["yield_over_t_per_ha"] or 0))
        return Value(Decimal(row["kg_n_per_t"]), self._citation(row))

    def removal_from_matrix(
        self, crop: Crop, crude_protein: Decimal, moisture: Decimal
    ) -> Value[tuple[Decimal, MatrixCell]] | Unknown:
        """kg N per t from Abschn. V Tab. 2, with the cell used."""
        table = "wheat" if crop.removal is Removal.WHEAT_MATRIX else "malting_barley"
        rows = [r for r in self._rows("removal_matrix.csv") if r["table"] == table]
        if not rows:
            return self._gap("removal_matrix.csv")
        proteins = sorted({Decimal(r["crude_protein_percent"]) for r in rows})
        moistures = sorted({Decimal(r["moisture_percent"]) for r in rows})
        cell = MatrixCell(_nearest(proteins, crude_protein), _nearest(moistures, moisture))
        row = next(
            r
            for r in rows
            if Decimal(r["crude_protein_percent"]) == cell.crude_protein
            and Decimal(r["moisture_percent"]) == cell.moisture
        )
        return Value((Decimal(row["kg_n_per_t"]), cell), self._citation(row), Rule.NEAREST_CELL)

    def predecessor_credit(self, credit_class: str) -> Value[tuple[str, Decimal]] | Unknown:
        """kg N per ha the following crop gets from this predecessor class, with its label."""
        rows = self._rows("predecessor_credits.csv")
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        row = next((r for r in rows if r["class"] == credit_class), None)
        if row is None:
            return Unknown(Gap.UNKNOWN_CREDIT_CLASS)
        return Value((row["label"], Decimal(row["credit_kg_n_per_ha"])), self._citation(row))

    def oepul16(self) -> Value[Oepul16] | Unknown:
        rows = self._rows("oepul16.csv")
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        row = rows[0]

        def number(name: str) -> Decimal | None:
            return Decimal(row[name]) if row[name] else None

        params = Oepul16(
            Decimal(row["carry_threshold"]),
            number("carry_cap"),
            Decimal(row["autumn_threshold"]),
        )
        return Value(params, self._citation(row))

    def guidance(self, source_id: str, ref: str, note: str | None = None) -> Citation:
        """A citation of a source no data row stands for, e.g. an AMA explanation."""
        return Citation(_sources()[source_id], ref, note)

    def predecessor_classes(self) -> tuple[tuple[str, str, Decimal], ...]:
        """Every predecessor class of this year: key, label and credit."""
        return tuple(
            (r["class"], r["label"], Decimal(r["credit_kg_n_per_ha"]))
            for r in self._rows("predecessor_credits.csv")
        )

    def fertiliser_factors(self, category: FertiliserCategory) -> Value[Factors] | Unknown:
        rows = self._rows("fertiliser_categories.csv")
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        row = next((r for r in rows if r["category"] == category), None)
        if row is None:
            return Unknown(Gap.NO_FACTOR)
        factors = Factors(Decimal(row["application_loss"]), Decimal(row["annual_availability"]))
        return Value(factors, self._citation(row))

    def farm_limit(self, limit: Limit) -> Value[FarmLimit] | Unknown:
        row = next((r for r in self._rows("farm_limits.csv") if r["key"] == limit), None)
        if row is None:
            return self._gap("farm_limits.csv")
        value = row["limit_kg_n_per_ha"]
        found = FarmLimit(
            Decimal(value) if value else None,
            frozenset(FertiliserCategory(c) for c in row["categories"].split(";") if c),
        )
        return Value(found, self._citation(row))

    def area_type(self, kg_number: int) -> Value[AreaType] | Unknown:
        """Table 2 applies in the cadastral municipalities of NAPV Anlage 5."""
        rows = [r for r in self._rows("areas.csv") if r["list"] == "napv_anlage5"]
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        row = next((r for r in rows if int(r["kg_nr"]) == kg_number), None)
        if row is None:
            return Value(AreaType.STANDARD, self._citation(rows[0]))
        return Value(AreaType.ANLAGE5, self._citation(row))

    def in_oepul16_area(self, kg_number: int) -> Value[bool] | Unknown:
        """Whether the KG belongs to the area of ÖPUL measure 16 (SRL Anhang G)."""
        rows = [r for r in self._rows("areas.csv") if r["list"] == "oepul16_annex_g"]
        if not rows:
            return Unknown(Gap.OUTSIDE_VALIDITY)
        row = next((r for r in rows if int(r["kg_nr"]) == kg_number), None)
        return Value(row is not None, self._citation(row or rows[0]))

    def sources(self) -> tuple[Source, ...]:
        """The sources of every rule valid in this Harvest Year."""
        used = {row["source"] for name in _DATA_FILES for row in self._rows(name)}
        return tuple(s for key, s in _sources().items() if key in used)

    def _rows(self, name: str) -> list[dict[str, str]]:
        year = self.harvest_year
        return [
            r
            for r in _table(name)
            if int(r["valid_from"]) <= year and (not r["valid_to"] or year <= int(r["valid_to"]))
        ]

    def _gap(self, name: str) -> Unknown:
        return Unknown(Gap.NO_VALUE if self._rows(name) else Gap.OUTSIDE_VALIDITY)

    def _cap_row(self, crop: Crop, area_type: AreaType, level: YieldLevel) -> bool:
        return any(
            r["crop"] == crop.key and r["area_type"] == area_type and r["level"] == level
            for r in self._rows("caps.csv")
        )

    def _citation(self, row: dict[str, str]) -> Citation:
        return Citation(_sources()[row["source"]], row["ref"], row.get("note") or None)


def rules_for(harvest_year: int) -> RuleSet:
    return RuleSet(harvest_year)


def known_predecessor_classes() -> frozenset[str]:
    """Every predecessor class of any version, for checking what a Farm states."""
    return frozenset(r["class"] for r in _table("predecessor_credits.csv"))


def land_use_variant(code: str) -> Variant | None:
    """The variant choice a Land Use leaves open in any version, for checking a choice."""
    found = {r["variant"] for r in _table("land_uses.csv") if r["ama_code"] == code.strip()}
    found.discard("")
    return Variant(found.pop()) if len(found) == 1 else None


_DATA_FILES = (
    "caps.csv",
    "yield_bands.csv",
    "removal_factors.csv",
    "removal_matrix.csv",
    "predecessor_credits.csv",
    "fertiliser_categories.csv",
    "land_uses.csv",
    "areas.csv",
    "oepul16.csv",
    "farm_limits.csv",
)


def _nearest(steps: list[Decimal], value: Decimal) -> Decimal:
    """The nearest step, clamped to the range; halves go to the higher step."""
    if value <= steps[0]:
        return steps[0]
    if value >= steps[-1]:
        return steps[-1]
    spacing = steps[1] - steps[0]
    index = ((value - steps[0]) / spacing).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return steps[min(int(index), len(steps) - 1)]


@cache
def _table(name: str) -> tuple[dict[str, str], ...]:
    text = (files("cropstar_api.fertilisation_rules") / name).read_text("utf-8")
    return tuple(csv.DictReader(line for line in text.splitlines() if not line.startswith("#")))


@dataclass(frozen=True)
class Review:
    """A check of one data file against its source (reviews.csv)."""

    file: str
    valid_from: int
    valid_to: int
    source_id: str
    source_version: str
    machine_check: str
    # Empty until a person compared the file with the legal text.
    reviewer: str | None
    reviewed_on: str | None


@cache
def reviews() -> tuple[Review, ...]:
    return tuple(
        Review(
            file=r["file"],
            valid_from=int(r["valid_from"]),
            valid_to=int(r["valid_to"]),
            source_id=r["source"],
            source_version=r["source_version"],
            machine_check=r["machine_check"],
            reviewer=r["reviewer"] or None,
            reviewed_on=r["reviewed_on"] or None,
        )
        for r in _table("reviews.csv")
    )


@cache
def _crops() -> dict[str, dict[str, str]]:
    return {row["crop"]: row for row in _table("crops.csv")}


@cache
def _sources() -> dict[str, Source]:
    return {
        row["id"]: Source(
            row["id"],
            row["short"],
            row["citation"],
            row["url"],
            row["retrieved_on"],
            row["note"],
        )
        for row in _table("sources.csv")
    }
