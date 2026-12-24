"""Which Land Uses count as active (see CONTEXT.md): what is farmed, as the Farm sees it. Only
filters and charts follow it; no figure does."""

from collections.abc import Mapping

from cropstar_api.land_use import UNPLANNED_CODE, LandUseCategory, land_use_category

_INACTIVE_CATEGORIES = {LandUseCategory.FALLOW, LandUseCategory.OTHER}
# "Sonstige Ackerflächen": ground that is not a crop, e.g. a manure heap.
_INACTIVE_CODES = {"661"}


def default_active(code: str) -> bool:
    """A Plot not planned yet is ground to farm."""
    if code == UNPLANNED_CODE:
        return True
    return code not in _INACTIVE_CODES and land_use_category(code) not in _INACTIVE_CATEGORIES


def is_active(code: str, overrides: Mapping[str, bool]) -> bool:
    return overrides.get(code, default_active(code))
