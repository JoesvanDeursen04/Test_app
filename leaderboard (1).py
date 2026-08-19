"""
GET /leaderboard/{tournament_id}
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Manager, ManagerSelection, Tournament
from app.schemas import LeaderboardEntryOut, LeaderboardOut
from app.services.points_engine import calculate_manager_tournament_points

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("/{tournament_id}", response_model=LeaderboardOut)
def get_leaderboard(tournament_id: int, db: Session = Depends(get_db)) -> LeaderboardOut:
    tournament = db.get(Tournament, tournament_id)
    if tournament is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tournament not found")

    manager_rows = db.execute(
        select(Manager.id, Manager.username)
        .join(ManagerSelection, ManagerSelection.manager_id == Manager.id)
        .where(ManagerSelection.tournament_id == tournament_id)
        .distinct()
    ).all()

    scored = []
    for manager_id, username in manager_rows:
        points = calculate_manager_tournament_points(db, manager_id, tournament_id)
        captain_id = db.execute(
            select(ManagerSelection.skater_id).where(
                ManagerSelection.manager_id == manager_id,
                ManagerSelection.tournament_id == tournament_id,
                ManagerSelection.is_captain.is_(True),
            )
        ).scalar_one_or_none()
        scored.append((manager_id, username, captain_id, points))

    # Simple sequential ranking (ties get consecutive ranks, not shared
    # ranks) -- swap in a dense-ranking pass here if you'd rather tie.
    scored.sort(key=lambda row: row[3], reverse=True)

    entries = [
        LeaderboardEntryOut(
            rank=i + 1,
            manager_id=manager_id,
            username=username,
            captain_skater_id=captain_id,
            tournament_points=points,
        )
        for i, (manager_id, username, captain_id, points) in enumerate(scored)
    ]
    return LeaderboardOut(tournament_id=tournament_id, entries=entries)
