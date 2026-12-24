"""The Farm's choice of active Land Uses: stated by Admins, read by every member."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select

from cropstar_api.active_land_uses import default_active, is_active
from cropstar_api.db import Db
from cropstar_api.farms import FarmMembership
from cropstar_api.land_use import UNPLANNED_CODE, LandUseCategory, land_use_category
from cropstar_api.models import Farm, Field, Membership, Plot
from cropstar_api.policy import Action, Actor, decide

router = APIRouter(prefix="/farms/{farm_id}/active-land-uses", tags=["farms"])


class ActiveLandUseOut(BaseModel):
    code: str
    name: str
    category: LandUseCategory
    active: bool


class ActiveLandUseBody(BaseModel):
    active: bool


@router.get("", operation_id="listActiveLandUses")
def list_active_land_uses(membership: FarmMembership, db: Db) -> list[ActiveLandUseOut]:
    """Every Land Use the Farm's Plots have had, in any Harvest Year."""
    overrides = db.get_one(Farm, membership.farm_id).land_use_activity
    rows = db.execute(
        select(Plot.land_use_code, Plot.land_use_name)
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == membership.farm_id, Plot.land_use_code != UNPLANNED_CODE)
        .order_by(Field.harvest_year)
    ).all()
    # The latest spelling of each code.
    names = {code: name for code, name in rows}
    return [
        ActiveLandUseOut(
            code=code,
            name=name,
            category=land_use_category(code),
            active=is_active(code, overrides),
        )
        for code, name in sorted(names.items(), key=lambda item: item[1])
    ]


@router.put("/{code}", status_code=status.HTTP_204_NO_CONTENT, operation_id="setActiveLandUse")
def set_active_land_use(
    code: str, body: ActiveLandUseBody, membership: FarmMembership, db: Db
) -> None:
    _require_admin(membership)
    farm = db.get_one(Farm, membership.farm_id)
    overrides = dict(farm.land_use_activity)
    if body.active == default_active(code):
        overrides.pop(code, None)
    else:
        overrides[code] = body.active
    farm.land_use_activity = overrides


def _require_admin(membership: Membership) -> None:
    decision = decide(Actor(membership.user_id, membership.role), Action.MANAGE_FARM)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
