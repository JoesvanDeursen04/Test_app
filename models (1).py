"""
SQLAlchemy ORM models for Inline Manager.

Tables: managers, skaters, tournaments, races, manager_selections, race_results.

Notable decisions:
  - Manager.is_admin gates the admin results-upload endpoint (Step 2).
  - Tournament.budget is a column (default 1,000,000), not a hardcoded
    constant, in case a future tournament type needs a different budget.
  - No stored "lock_time" on Tournament: the rule is "1 hour before the
    first race", derived from MIN(Race.date) in the team-selection
    service (Step 2) rather than cached here, so it can't go stale if
    races are edited after the tournament is created.
  - RaceResult.points_earned is the RAW score from finishing position.
    The captain x1.5 multiplier is manager-specific (two managers can
    own the same skater with different captain status), so it's applied
    when aggregating a manager's tournament total (Step 2), never stored
    per-race.
  - RaceResult.result_status covers finished/dnf/dns/dsq; position is
    nullable since non-finishes have none.
  - ManagerSelection.purchase_price snapshots Skater.value_price at pick
    time, so a later price change doesn't rewrite a locked tournament's
    budget history.
  - "Exactly one captain" per manager/tournament is enforced here via a
    partial unique index (Postgres-specific). "Exactly 5 skaters" is a
    cross-row COUNT(*) rule a column constraint can't express, so it's
    enforced in the Step 2 service layer instead.
"""

import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


# ---------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------

class GenderEnum(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"


class TournamentType(str, enum.Enum):
    SINGLE_WEEKEND = "single_weekend"
    SERIES = "series"


class RaceStatus(str, enum.Enum):
    UPCOMING = "upcoming"
    LIVE = "live"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ResultStatus(str, enum.Enum):
    FINISHED = "finished"
    DNF = "dnf"
    DNS = "dns"
    DSQ = "dsq"


class CosmeticCategory(str, enum.Enum):
    AVATAR = "avatar"
    THEME = "theme"
    BADGE = "badge"


# ---------------------------------------------------------------------
# Manager
# ---------------------------------------------------------------------

class Manager(Base):
    __tablename__ = "managers"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    overall_points: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    # Gamification (cosmetic shop currency + XP), derived from overall_points
    # and recalculated alongside it -- see services/gamification.py. Not the
    # same thing as overall_points: this never affects competition standing.
    im_earned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    im_spent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # only changes on purchase
    xp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    selections: Mapped[list["ManagerSelection"]] = relationship(
        back_populates="manager", cascade="all, delete-orphan"
    )
    cosmetics: Mapped[list["ManagerCosmetic"]] = relationship(back_populates="manager", cascade="all, delete-orphan")
    achievements: Mapped[list["ManagerAchievement"]] = relationship(back_populates="manager", cascade="all, delete-orphan")

    @property
    def im_balance(self) -> int:
        """Spendable cosmetic-shop currency: lifetime earned minus spent."""
        return self.im_earned - self.im_spent

    def __repr__(self) -> str:
        return f"<Manager id={self.id} username={self.username!r}>"


# ---------------------------------------------------------------------
# Skater
# ---------------------------------------------------------------------

class Skater(Base):
    __tablename__ = "skaters"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    gender: Mapped[GenderEnum] = mapped_column(SAEnum(GenderEnum, name="gender_enum"), nullable=False)
    team_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    # No default on purpose: every senior skater needs an explicit,
    # deliberate price from the admin -- silently defaulting to 0 could
    # mask a data-entry mistake and would break budget validation.
    value_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    is_active_senior: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    selections: Mapped[list["ManagerSelection"]] = relationship(back_populates="skater")
    race_results: Mapped[list["RaceResult"]] = relationship(back_populates="skater")

    __table_args__ = (
        CheckConstraint("value_price >= 0", name="ck_skater_value_price_nonnegative"),
    )

    def __repr__(self) -> str:
        return f"<Skater id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------
# Tournament
# ---------------------------------------------------------------------

class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[TournamentType] = mapped_column(SAEnum(TournamentType, name="tournament_type_enum"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("1000000.00"))
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    races: Mapped[list["Race"]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan", order_by="Race.date"
    )
    selections: Mapped[list["ManagerSelection"]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_tournament_dates_valid"),
    )

    def __repr__(self) -> str:
        return f"<Tournament id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------
# Race
# ---------------------------------------------------------------------

class Race(Base):
    __tablename__ = "races"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name_distance: Mapped[str] = mapped_column(String(100), nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[RaceStatus] = mapped_column(
        SAEnum(RaceStatus, name="race_status_enum"), nullable=False, default=RaceStatus.UPCOMING
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    tournament: Mapped["Tournament"] = relationship(back_populates="races")
    results: Mapped[list["RaceResult"]] = relationship(back_populates="race", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Race id={self.id} name_distance={self.name_distance!r}>"


# ---------------------------------------------------------------------
# ManagerSelection  (a manager's 5-skater team for one tournament)
# ---------------------------------------------------------------------

class ManagerSelection(Base):
    __tablename__ = "manager_selections"

    id: Mapped[int] = mapped_column(primary_key=True)
    manager_id: Mapped[int] = mapped_column(
        ForeignKey("managers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tournament_id: Mapped[int] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # RESTRICT (not CASCADE): don't let a skater row disappear out from
    # under historical picks -- deactivate via is_active_senior instead.
    skater_id: Mapped[int] = mapped_column(
        ForeignKey("skaters.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    is_captain: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    manager: Mapped["Manager"] = relationship(back_populates="selections")
    tournament: Mapped["Tournament"] = relationship(back_populates="selections")
    skater: Mapped["Skater"] = relationship(back_populates="selections")

    __table_args__ = (
        # A manager can only pick a given skater once per tournament.
        UniqueConstraint("manager_id", "tournament_id", "skater_id", name="uq_manager_tournament_skater"),
        # A manager can only have ONE captain per tournament.
        # Partial unique index -- Postgres-specific (ignored on other
        # dialects, which is fine for e.g. running tests on SQLite).
        Index(
            "uq_one_captain_per_manager_tournament",
            "manager_id",
            "tournament_id",
            unique=True,
            postgresql_where=text("is_captain IS TRUE"),
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ManagerSelection manager_id={self.manager_id} "
            f"tournament_id={self.tournament_id} skater_id={self.skater_id}>"
        )


# ---------------------------------------------------------------------
# RaceResult
# ---------------------------------------------------------------------

class RaceResult(Base):
    __tablename__ = "race_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    race_id: Mapped[int] = mapped_column(
        ForeignKey("races.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skater_id: Mapped[int] = mapped_column(
        ForeignKey("skaters.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # Nullable: DNF / DNS / DSQ skaters have no finishing position.
    position: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    result_status: Mapped[ResultStatus] = mapped_column(
        SAEnum(ResultStatus, name="result_status_enum"), nullable=False, default=ResultStatus.FINISHED
    )
    # Raw points from this single race -- see module docstring for how
    # the captain multiplier is layered on top, elsewhere.
    points_earned: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    race: Mapped["Race"] = relationship(back_populates="results")
    skater: Mapped["Skater"] = relationship(back_populates="race_results")

    __table_args__ = (
        UniqueConstraint("race_id", "skater_id", name="uq_race_skater_result"),
        CheckConstraint("position IS NULL OR position > 0", name="ck_race_result_position_positive"),
    )

    def __repr__(self) -> str:
        return f"<RaceResult race_id={self.race_id} skater_id={self.skater_id} position={self.position}>"


# ---------------------------------------------------------------------
# Sponsor  ("Powered by" strip, admin-managed)
# ---------------------------------------------------------------------

class Sponsor(Base):
    __tablename__ = "sponsors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    logo_url: Mapped[str] = mapped_column(String(500), nullable=False)
    link_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self) -> str:
        return f"<Sponsor id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------
# Cosmetic shop (avatars / themes / badges -- no gameplay effect)
# ---------------------------------------------------------------------

class CosmeticItem(Base):
    __tablename__ = "cosmetic_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[CosmeticCategory] = mapped_column(
        SAEnum(CosmeticCategory, name="cosmetic_category_enum"), nullable=False
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    price_im: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (CheckConstraint("price_im >= 0", name="ck_cosmetic_price_nonnegative"),)

    def __repr__(self) -> str:
        return f"<CosmeticItem id={self.id} name={self.name!r}>"


class ManagerCosmetic(Base):
    """
    A manager's owned cosmetic item. is_equipped is meant to be exclusive
    per category (one equipped avatar, one equipped theme at a time) --
    enforced in routers/shop.py, not at the DB level, since "exclusive
    within category" needs a join to CosmeticItem that a simple column
    constraint can't express.
    """

    __tablename__ = "manager_cosmetics"

    id: Mapped[int] = mapped_column(primary_key=True)
    manager_id: Mapped[int] = mapped_column(ForeignKey("managers.id", ondelete="CASCADE"), nullable=False, index=True)
    cosmetic_item_id: Mapped[int] = mapped_column(
        ForeignKey("cosmetic_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_equipped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    manager: Mapped["Manager"] = relationship(back_populates="cosmetics")
    cosmetic_item: Mapped["CosmeticItem"] = relationship()

    __table_args__ = (UniqueConstraint("manager_id", "cosmetic_item_id", name="uq_manager_cosmetic_item"),)

    def __repr__(self) -> str:
        return f"<ManagerCosmetic manager_id={self.manager_id} cosmetic_item_id={self.cosmetic_item_id}>"


# ---------------------------------------------------------------------
# Achievements
# ---------------------------------------------------------------------

class Achievement(Base):
    __tablename__ = "achievements"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # stable key, checked in code
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    icon_url: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self) -> str:
        return f"<Achievement id={self.id} code={self.code!r}>"


class ManagerAchievement(Base):
    __tablename__ = "manager_achievements"

    id: Mapped[int] = mapped_column(primary_key=True)
    manager_id: Mapped[int] = mapped_column(ForeignKey("managers.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_id: Mapped[int] = mapped_column(
        ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False, index=True
    )
    earned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    manager: Mapped["Manager"] = relationship(back_populates="achievements")
    achievement: Mapped["Achievement"] = relationship()

    __table_args__ = (UniqueConstraint("manager_id", "achievement_id", name="uq_manager_achievement"),)

    def __repr__(self) -> str:
        return f"<ManagerAchievement manager_id={self.manager_id} achievement_id={self.achievement_id}>"
