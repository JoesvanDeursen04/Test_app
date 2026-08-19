"""
GET /tournaments, GET /tournaments/{id}/races
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Race, Tournament
from app.schemas import RaceOut, TournamentOut, TournamentRacesOut
from app.services.team_validation import get_tournament_lock_time

router = APIRouter(prefix="/tournaments", tags=["tournaments"])


@router.get("", response_model=list[TournamentOut])
def list_tournaments(db: Session = Depends(get_db)) -> list[Tournament]:
    return db.execute(select(Tournament).order_by(Tournament.start_date.desc())).scalars().all()


@router.get("/{tournament_id}/races", response_model=TournamentRacesOut)
def get_tournament_races(tournament_id: int, db: Session = Depends(get_db)) -> TournamentRacesOut:
    tournament = db.get(Tournament, tournament_id)
    if tournament is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tournament not found")

    races = db.execute(
        select(Race).where(Race.tournament_id == tournament_id).order_by(Race.date.asc())
    ).scalars().all()

    lock_time = get_tournament_lock_time(db, tournament_id)
    is_locked = lock_time is not None and datetime.now(timezone.utc) >= lock_time

    return TournamentRacesOut(
        tournament=TournamentOut.model_validate(tournament),
        races=[RaceOut.model_validate(r) for r in races],
        lock_time=lock_time,
        is_locked=is_locked,
    )
