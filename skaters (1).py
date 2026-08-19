"""
GET /skaters
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GenderEnum, Skater
from app.schemas import SkaterOut

router = APIRouter(prefix="/skaters", tags=["skaters"])


@router.get("", response_model=list[SkaterOut])
def list_skaters(
    gender: Optional[GenderEnum] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Skater]:
    """Senior skaters only (is_active_senior=True) -- the platform's only category."""
    stmt = select(Skater).where(Skater.is_active_senior.is_(True))
    if gender is not None:
        stmt = stmt.where(Skater.gender == gender)
    return db.execute(stmt.order_by(Skater.value_price.desc())).scalars().all()
