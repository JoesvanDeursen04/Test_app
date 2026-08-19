"""
Points Calculation Engine.

Two-stage scoring:
  1. Real-world finishing position -> raw points, via POSITION_POINTS below.
     Stored on RaceResult.points_earned (never multiplied).
  2. A manager's tournament total = sum of their 5 skaters' raw points
     across every race in the tournament, with whichever skater the
     manager marked as captain multiplied by CAPTAIN_MULTIPLIER. This has
     to happen at aggregation time (not stored on RaceResult) because two
     different managers can own the same skater with different captain
     status.

POSITION_POINTS only has two anchor values from the spec (1st=100,
2nd=85); the rest of the curve is a reasonable smooth decay filled in as
a placeholder -- swap it for the real KNSB/Sportity scoring table
whenever you have it. Everything downstream reads from this one dict.
"""
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Manager, ManagerSelection, Race, RaceResult, ResultStatus

POSITION_POINTS: dict[int, int] = {
    1: 100, 2: 85, 3: 73, 4: 63, 5: 55,
    6: 48, 7: 42, 8: 37, 9: 33, 10: 29,
    11: 26, 12: 23, 13: 20, 14: 18, 15: 16,
    16: 14, 17: 12, 18: 10, 19: 8, 20: 6,
}
POINTS_BEYOND_TABLE = 0
NON_FINISH_POINTS = 0
CAPTAIN_MULTIPLIER = Decimal("1.5")


def calculate_race_points(position: Optional[int], result_status: ResultStatus) -> Decimal:
    """Raw points for a single skater's result in a single race."""
    if result_status != ResultStatus.FINISHED or position is None:
        return Decimal(NON_FINISH_POINTS)
    return Decimal(POSITION_POINTS.get(position, POINTS_BEYOND_TABLE))


def upsert_race_result(
    db: Session,
    race_id: int,
    skater_id: int,
    position: Optional[int],
    result_status: ResultStatus,
) -> RaceResult:
    """Create or update the RaceResult for (race_id, skater_id), computing points_earned."""
    points = calculate_race_points(position, result_status)

    result = db.execute(
        select(RaceResult).where(RaceResult.race_id == race_id, RaceResult.skater_id == skater_id)
    ).scalar_one_or_none()

    if result is None:
        result = RaceResult(race_id=race_id, skater_id=skater_id)
        db.add(result)

    result.position = position
    result.result_status = result_status
    result.points_earned = points
    return result


def calculate_manager_tournament_points(db: Session, manager_id: int, tournament_id: int) -> Decimal:
    """
    Sum of raw points across every race in the tournament for this manager's
    5 selected skaters, with the captain's total multiplied by 1.5.
    """
    selections = db.execute(
        select(ManagerSelection).where(
            ManagerSelection.manager_id == manager_id,
            ManagerSelection.tournament_id == tournament_id,
        )
    ).scalars().all()

    total = Decimal("0.00")
    for selection in selections:
        skater_race_points = db.execute(
            select(RaceResult.points_earned)
            .join(Race, Race.id == RaceResult.race_id)
            .where(RaceResult.skater_id == selection.skater_id, Race.tournament_id == tournament_id)
        ).scalars().all()

        skater_total = sum(skater_race_points, Decimal("0.00"))
        if selection.is_captain:
            skater_total *= CAPTAIN_MULTIPLIER
        total += skater_total

    return total


def recalculate_manager_overall_points(db: Session, manager_id: int) -> Decimal:
    """
    Manager.overall_points = sum of this manager's tournament totals, across
    every tournament they've selected a team in. Call after any result
    update, or selection/captain change, that could shift a manager's score.
    """
    manager = db.get(Manager, manager_id)
    if manager is None:
        raise ValueError(f"Manager {manager_id} not found")

    tournament_ids = db.execute(
        select(ManagerSelection.tournament_id).where(ManagerSelection.manager_id == manager_id).distinct()
    ).scalars().all()

    total = Decimal("0.00")
    for tournament_id in tournament_ids:
        total += calculate_manager_tournament_points(db, manager_id, tournament_id)

    manager.overall_points = total
    db.add(manager)
    return total


def get_affected_manager_ids(db: Session, skater_ids: list[int]) -> list[int]:
    """Every manager who has selected any of the given skaters, in any tournament."""
    if not skater_ids:
        return []
    return list(
        db.execute(
            select(ManagerSelection.manager_id).where(ManagerSelection.skater_id.in_(skater_ids)).distinct()
        ).scalars().all()
    )
