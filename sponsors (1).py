"""GET /sponsors -- public "Powered by" strip, ordered for display."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Sponsor
from app.schemas import SponsorOut

router = APIRouter(prefix="/sponsors", tags=["sponsors"])


@router.get("", response_model=list[SponsorOut])
def list_sponsors(db: Session = Depends(get_db)) -> list[Sponsor]:
    return (
        db.execute(select(Sponsor).where(Sponsor.is_active.is_(True)).order_by(Sponsor.display_order.asc()))
        .scalars()
        .all()
    )
