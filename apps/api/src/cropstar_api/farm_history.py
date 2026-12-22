"""What grew on the Farm's ground: every Plot's Land Use, Harvest Year and main Predecessor.

The habit that Suggestions and candidate crops are drawn from (ADR 0005).
"""

import uuid
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import crop_plan_suggestions as suggestions
from cropstar_api.models import Field, Plot, plot_predecessors


class History:
    def __init__(
        self,
        land_uses: dict[uuid.UUID, str],
        years: dict[uuid.UUID, int],
        predecessor: dict[uuid.UUID, uuid.UUID],
    ):
        self.land_uses = land_uses
        self.years = years
        self.predecessor = predecessor
        self.successors = suggestions.successor_counts(
            (land_uses[earlier], land_uses[plot]) for plot, earlier in predecessor.items()
        )
        # In how many Harvest Years each Land Use grew on the Farm.
        grown = {(land_uses[plot], years[plot]) for plot in land_uses}
        self.years_grown: Counter[str] = Counter(code for code, _ in grown)

    @classmethod
    def load(cls, db: Session, farm_id: uuid.UUID) -> "History":
        rows = db.execute(
            select(Plot.id, Plot.land_use_code, Field.harvest_year)
            .join(Field, Plot.field_id == Field.id)
            .where(Field.farm_id == farm_id)
        ).all()
        land_uses = {plot_id: code for plot_id, code, _ in rows}
        years = {plot_id: harvest_year for plot_id, _, harvest_year in rows}
        links = db.execute(
            select(
                plot_predecessors.c.plot_id,
                plot_predecessors.c.predecessor_id,
                plot_predecessors.c.overlap,
            ).where(plot_predecessors.c.plot_id.in_(land_uses))
        ).all()
        # The Predecessor covering most of a Plot stands for its ground.
        best: dict[uuid.UUID, tuple[float, uuid.UUID]] = {}
        for plot_id, predecessor_id, overlap in links:
            if predecessor_id in land_uses and (
                plot_id not in best or float(overlap) > best[plot_id][0]
            ):
                best[plot_id] = (float(overlap), predecessor_id)
        return cls(land_uses, years, {plot: earlier for plot, (_, earlier) in best.items()})

    def dated(self, plot_id: uuid.UUID) -> list[tuple[int, str]]:
        """(Harvest Year, Land Use) on the Plot's ground, oldest first, ending with its own."""
        chain = [(self.years[plot_id], self.land_uses[plot_id])]
        current, seen = plot_id, {plot_id}
        while (earlier := self.predecessor.get(current)) is not None and earlier not in seen:
            chain.append((self.years[earlier], self.land_uses[earlier]))
            current = earlier
            seen.add(earlier)
        return chain[::-1]

    def sequence(self, plot_id: uuid.UUID) -> list[str]:
        """The Land Uses on the Plot's ground, oldest first, ending with its own."""
        return [code for _, code in self.dated(plot_id)]
