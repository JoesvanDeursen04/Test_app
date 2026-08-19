"""
Team-selection business rules: budget, lock-time, and skater eligibility.

Raises fastapi.HTTPException directly (rather than a custom exception
type) so routers can call these functions and not need their own
try/except translation layer.
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import ManagerSelection, Race, Skater, Tournament

LOCK_WINDOW = timedelta(hours=1)
REQUIRED_TEAM_SIZE = 5


def get_tournament_lock_time(db: Session, tournament_id: int) -> Optional[datetime]:
    """1 hour before the tournament's first race. None if it has no races yet."""
    first_race_time = db.execute(
        select(Race.date).where(Race.tournament_id == tournament_id).order_by(Race.date.asc()).limit(1)
    ).scalar_one_or_none()
    if first_race_time is None:
        return None
    return first_race_time - LOCK_WINDOW


def assert_tournament_open_for_selection(db: Session, tournament: Tournament) -> None:
    if not tournament.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tournament is not active")

    lock_time = get_tournament_lock_time(db, tournament.id)
    if lock_time is not None and datetime.now(timezone.utc) >= lock_time:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Team selection for this tournament locked at {lock_time.isoformat()}",
        )


def validate_and_price_selection(
    db: Session, tournament: Tournament, skater_ids: list[int], captain_skater_id: int
) -> list[Skater]:
    """
    Runs every team-selection rule and returns the 5 Skater rows in
    skater_ids order. Raises HTTPException on the first rule violation.
    """
    if len(skater_ids) != REQUIRED_TEAM_SIZE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Exactly {REQUIRED_TEAM_SIZE} skaters are required")

    if captain_skater_id not in skater_ids:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "captain_skater_id must be one of the selected skaters")

    skaters = db.execute(select(Skater).where(Skater.id.in_(skater_ids))).scalars().all()
    found_ids = {s.id for s in skaters}
    missing = set(skater_ids) - found_ids
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown skater id(s): {sorted(missing)}")

    inactive = [s.name for s in skaters if not s.is_active_senior]
    if inactive:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Not eligible (senior, active skaters only): {', '.join(inactive)}",
        )

    total_cost = sum((s.value_price for s in skaters), Decimal("0.00"))
    if total_cost > tournament.budget:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Team costs {total_cost}, which exceeds the tournament budget of {tournament.budget}",
        )

    skaters_by_id = {s.id: s for s in skaters}
    return [skaters_by_id[sid] for sid in skater_ids]


def replace_manager_selection(
    db: Session, manager_id: int, tournament: Tournament, skater_ids: list[int], captain_skater_id: int
) -> list[ManagerSelection]:
    """
    Validates the team, then atomically replaces the manager's selection for
    this tournament (delete-then-insert -- re-picking before lock time is
    allowed, and a full replace is simpler to reason about than a diff).
    """
    assert_tournament_open_for_selection(db, tournament)
    skaters = validate_and_price_selection(db, tournament, skater_ids, captain_skater_id)

    db.execute(
        delete(ManagerSelection).where(
            ManagerSelection.manager_id == manager_id,
            ManagerSelection.tournament_id == tournament.id,
        )
    )

    new_selections = [
        ManagerSelection(
            manager_id=manager_id,
            tournament_id=tournament.id,
            skater_id=skater.id,
            is_captain=(skater.id == captain_skater_id),
            purchase_price=skater.value_price,
        )
        for skater in skaters
    ]
    db.add_all(new_selections)
    db.flush()  # populate IDs without committing -- the router controls the transaction
    return new_selections
