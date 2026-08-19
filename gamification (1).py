"""
Gamification: XP/level progression and achievement unlocking.

XP and IM-earned both derive 1:1 from overall_points for now -- the
simplest possible rule, and a clearly-labeled placeholder like the
points table in points_engine.py. Swap xp_for_level() / the derivation
in recalculate_gamification() for something more nuanced whenever you
have real design numbers.

Kept free of any Pydantic/schema imports on purpose, matching how
team_validation.py and points_engine.py work: services operate on ORM
models and return plain Python types, routers translate to/from the API
schemas.
"""
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Achievement, Manager, ManagerAchievement, ManagerSelection

LEVEL_XP_STEP = 120  # XP required to complete level N is LEVEL_XP_STEP * N


def xp_for_level(level: int) -> int:
    """XP required to complete `level` (i.e. go from `level` to `level + 1`)."""
    return LEVEL_XP_STEP * level


def level_progress(total_xp: int) -> tuple[int, int, int]:
    """Returns (level, xp_into_current_level, xp_needed_for_current_level)."""
    level = 1
    remaining = total_xp
    while remaining >= xp_for_level(level):
        remaining -= xp_for_level(level)
        level += 1
    return level, remaining, xp_for_level(level)


@dataclass
class GamificationStats:
    xp: int
    level: int
    xp_into_level: int
    xp_for_level: int
    im_balance: int


def gamification_stats(manager: Manager) -> GamificationStats:
    level, xp_into, xp_needed = level_progress(manager.xp)
    return GamificationStats(
        xp=manager.xp, level=level, xp_into_level=xp_into, xp_for_level=xp_needed, im_balance=manager.im_balance
    )


def recalculate_gamification(db: Session, manager_id: int) -> None:
    """
    Call this alongside recalculate_manager_overall_points() (points_engine.py)
    wherever a manager's score might have changed, so XP/IM stay in sync
    with competition results. im_spent is untouched here -- it only ever
    changes via an actual shop purchase (see routers/shop.py).
    """
    manager = db.get(Manager, manager_id)
    if manager is None:
        return
    derived = int(manager.overall_points)
    manager.xp = derived
    manager.im_earned = derived
    db.add(manager)


# ---------------------------------------------------------------------
# Achievements
# ---------------------------------------------------------------------
# Starter examples -- add more rules as you design your real achievement
# set. Each rule's code needs a matching row in the achievements table
# (see app/seed_achievements.py) before it can actually be awarded;
# unrecognized codes are silently skipped, so this stays safe to call
# even before you've seeded anything.

def check_and_award_achievements(db: Session, manager_id: int) -> list[str]:
    """Checks starter unlock rules for one manager and awards any newly
    earned achievements. Returns the codes of achievements newly awarded."""
    manager = db.get(Manager, manager_id)
    if manager is None:
        return []

    selection_count = db.execute(
        select(ManagerSelection.id).where(ManagerSelection.manager_id == manager_id).limit(1)
    ).first()

    candidate_codes: list[str] = []
    if selection_count is not None:
        candidate_codes.append("first_team")
    if manager.overall_points >= 500:
        candidate_codes.append("500_points")

    newly_awarded: list[str] = []
    for code in candidate_codes:
        achievement = db.execute(select(Achievement).where(Achievement.code == code)).scalar_one_or_none()
        if achievement is None:
            continue  # not seeded yet -- skip rather than error

        already_has = db.execute(
            select(ManagerAchievement.id).where(
                ManagerAchievement.manager_id == manager_id,
                ManagerAchievement.achievement_id == achievement.id,
            )
        ).first()
        if already_has is None:
            db.add(ManagerAchievement(manager_id=manager_id, achievement_id=achievement.id))
            newly_awarded.append(code)

    return newly_awarded
