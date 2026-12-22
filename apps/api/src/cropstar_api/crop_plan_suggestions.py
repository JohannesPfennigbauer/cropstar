"""Crop Plan Suggestions: what the Farm's habit suggests for a Plot's next Harvest Years.

Pure: no database. Suggestions come from the Plot's Standard Rotation, where the Land Use is
found in it, else from the Land Use that most often followed on this Farm; both say where they
come from. They describe habit, never quality (ADR 0005), and are never stored.
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Rotation:
    id: str
    name: str
    land_use_codes: tuple[str, ...]


@dataclass(frozen=True)
class FromRotation:
    rotation_id: str
    rotation_name: str
    # 1-based position of the suggested Land Use in the rotation.
    position: int


@dataclass(frozen=True)
class FromSuccessor:
    # The Land Use it followed, and how often it did on this Farm.
    after: str
    count: int


@dataclass(frozen=True)
class Suggestion:
    harvest_year: int
    land_use_code: str
    origin: FromRotation | FromSuccessor


Successors = Mapping[str, Counter[str]]


def successor_counts(pairs: Iterable[tuple[str, str]]) -> dict[str, Counter[str]]:
    """How often each Land Use followed each other one: from (earlier, later) pairs."""
    counts: dict[str, Counter[str]] = {}
    for earlier, later in pairs:
        counts.setdefault(earlier, Counter())[later] += 1
    return counts


def frequent_successors(successors: Successors, land_use_code: str) -> list[tuple[str, int]]:
    """What followed `land_use_code` on this Farm, most often first; ties by code."""
    counter = successors.get(land_use_code, Counter())
    return sorted(counter.items(), key=lambda item: (-item[1], item[0]))


def suggest(
    sequence: Sequence[str],
    years: Sequence[int],
    planned: Mapping[int, str],
    rotation: Rotation | None,
    successors: Successors,
) -> list[Suggestion]:
    """Suggestions for the `years` not yet `planned`.

    `sequence` is what grew on the ground, oldest first, ending with the Plot's own Land Use.
    Planned years continue the sequence as they are; each suggestion continues it too, so the
    rotation is followed from wherever the chain stands.
    """
    chain = list(sequence)
    result: list[Suggestion] = []
    for year in years:
        if year in planned:
            chain.append(planned[year])
            continue
        suggestion = _next(chain, year, rotation, successors)
        if suggestion is None:
            # Without a suggestion the chain has no known end; later years stay open.
            break
        result.append(suggestion)
        chain.append(suggestion.land_use_code)
    return result


def _next(
    chain: Sequence[str], year: int, rotation: Rotation | None, successors: Successors
) -> Suggestion | None:
    if not chain:
        return None
    if rotation is not None and chain[-1] in rotation.land_use_codes:
        position = _position(chain, rotation.land_use_codes)
        following = (position + 1) % len(rotation.land_use_codes)
        return Suggestion(
            year,
            rotation.land_use_codes[following],
            FromRotation(rotation.id, rotation.name, following + 1),
        )
    frequent = frequent_successors(successors, chain[-1])
    if not frequent:
        return None
    code, count = frequent[0]
    return Suggestion(year, code, FromSuccessor(chain[-1], count))


def _position(chain: Sequence[str], codes: Sequence[str]) -> int:
    """Where in the rotation the chain stands: of the positions holding its last Land Use, the
    one whose predecessors in the rotation match the chain furthest back. A rotation with two
    years of clover grass tells the first year from the second this way."""
    size = len(codes)

    def matched(index: int) -> int:
        length = 0
        while (
            length < len(chain)
            and length < size
            and codes[(index - length) % size] == chain[-1 - length]
        ):
            length += 1
        return length

    candidates = [index for index, code in enumerate(codes) if code == chain[-1]]
    return max(candidates, key=lambda index: (matched(index), -index))
