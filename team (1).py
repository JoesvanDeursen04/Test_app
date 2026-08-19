"""
POST /team/select, GET /team/{tournament_id}
"""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_manager
from app.models import Manager, ManagerSelection, Tournament
from app.schemas import SelectedSkaterOut, SkaterOut, TeamSelectionCreate, TeamSelectionOut
from app.services.points_engine import recalculate_manager_overall_points
from app.services.gamification import check_and_award_achievements, recalculate_gamification
from app.services.team_validation import replace_manager_selection

router = APIRouter(prefix="/team", tags=["team"])


def _build_team_out(tournament: Tournament, selections: list[ManagerSelection], manager_id: int) -> TeamSelectionOut:
    total_spent = sum((s.purchase_price for s in selections), Decimal("0.00"))
    return TeamSelectionOut(
        manager_id=manager_id,
        tournament_id=tournament.id,
        budget=tournament.budget,
        total_spent=total_spent,
        remaining_budget=tournament.budget - total_spent,
        skaters=[
            SelectedSkaterOut(
                skater=SkaterOut.model_validate(s.skater), is_captain=s.is_captain, purchase_price=s.purchase_price
            )
            for s in selections
        ],
    )


@router.post("/select", response_model=TeamSelectionOut, status_code=status.HTTP_201_CREATED)
def select_team(
    payload: TeamSelectionCreate,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
) -> TeamSelectionOut:
    tournament = db.get(Tournament, payload.tournament_id)
    if tournament is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tournament not found")

    selections = replace_manager_selection(
        db,
        manager_id=manager.id,
        tournament=tournament,
        skater_ids=payload.skater_ids,
        captain_skater_id=payload.captain_skater_id,
    )
    recalculate_manager_overall_points(db, manager.id)
    recalculate_gamification(db, manager.id)
    check_and_award_achievements(db, manager.id)

    # Build the response before committing, so we're not touching any
    # attributes SQLAlchemy will expire once the transaction closes.
    response = _build_team_out(tournament, selections, manager.id)
    db.commit()
    return response


@router.get("/{tournament_id}", response_model=TeamSelectionOut)
def get_my_team(
    tournament_id: int,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
) -> TeamSelectionOut:
    tournament = db.get(Tournament, tournament_id)
    if tournament is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tournament not found")

    selections = db.execute(
        select(ManagerSelection).where(
            ManagerSelection.manager_id == manager.id,
            ManagerSelection.tournament_id == tournament_id,
        )
    ).scalars().all()
    if not selections:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No team selected for this tournament yet")

    return _build_team_out(tournament, selections, manager.id)
