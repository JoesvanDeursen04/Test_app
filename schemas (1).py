"""
Pydantic request/response schemas.

Naming convention: *Create/*In for request bodies, *Out for responses.
Response schemas never include password_hash.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models import CosmeticCategory, GenderEnum, RaceStatus, ResultStatus, TournamentType


# ---------------------------------------------------------------------
# Auth / Manager
# ---------------------------------------------------------------------

class ManagerCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class GamificationOut(BaseModel):
    """Not built from an ORM attribute directly -- routers construct this
    from services/gamification.py's level_progress() + Manager.im_balance."""

    xp: int
    level: int
    xp_into_level: int
    xp_for_level: int
    im_balance: int


class ManagerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    overall_points: Decimal
    is_admin: bool
    created_at: datetime
    gamification: GamificationOut


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------------
# Skater
# ---------------------------------------------------------------------

class SkaterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    gender: GenderEnum
    team_name: Optional[str]
    value_price: Decimal
    is_active_senior: bool


# ---------------------------------------------------------------------
# Tournament / Race
# ---------------------------------------------------------------------

class RaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tournament_id: int
    name_distance: str
    date: datetime
    status: RaceStatus


class TournamentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: TournamentType
    start_date: date
    end_date: date
    budget: Decimal
    is_active: bool


class TournamentRacesOut(BaseModel):
    """Response for GET /tournaments/{id}/races: races plus derived lock info."""

    tournament: TournamentOut
    races: list[RaceOut]
    lock_time: Optional[datetime]
    is_locked: bool


# ---------------------------------------------------------------------
# Team selection
# ---------------------------------------------------------------------

class TeamSelectionCreate(BaseModel):
    tournament_id: int
    skater_ids: list[int] = Field(min_length=5, max_length=5)
    captain_skater_id: int

    @field_validator("skater_ids")
    @classmethod
    def no_duplicate_skaters(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v):
            raise ValueError("skater_ids must not contain duplicates")
        return v

    @model_validator(mode="after")
    def captain_must_be_in_selection(self) -> "TeamSelectionCreate":
        if self.captain_skater_id not in self.skater_ids:
            raise ValueError("captain_skater_id must be one of the 5 skater_ids")
        return self


class SelectedSkaterOut(BaseModel):
    skater: SkaterOut
    is_captain: bool
    purchase_price: Decimal


class TeamSelectionOut(BaseModel):
    manager_id: int
    tournament_id: int
    budget: Decimal
    total_spent: Decimal
    remaining_budget: Decimal
    skaters: list[SelectedSkaterOut]


# ---------------------------------------------------------------------
# Leaderboard
# ---------------------------------------------------------------------

class LeaderboardEntryOut(BaseModel):
    rank: int
    manager_id: int
    username: str
    captain_skater_id: Optional[int]
    tournament_points: Decimal


class LeaderboardOut(BaseModel):
    tournament_id: int
    entries: list[LeaderboardEntryOut]


# ---------------------------------------------------------------------
# Admin: results ingestion
# ---------------------------------------------------------------------

class RaceResultIn(BaseModel):
    race_id: int
    skater_id: int
    position: Optional[int] = None
    result_status: ResultStatus = ResultStatus.FINISHED

    @model_validator(mode="after")
    def position_matches_status(self) -> "RaceResultIn":
        if self.result_status == ResultStatus.FINISHED and self.position is None:
            raise ValueError("position is required when result_status is 'finished'")
        if self.result_status != ResultStatus.FINISHED and self.position is not None:
            raise ValueError("position must be omitted when result_status is not 'finished'")
        return self


class UnmatchedRowOut(BaseModel):
    """A PDF row that couldn't be confidently matched to a race/skater -- needs a human look."""

    race_label: str
    name_club_blob: str
    result_raw: str
    reason: str


class ResultsUploadOut(BaseModel):
    race_ids_affected: list[int]
    results_written: int
    managers_recalculated: int
    rows_needing_review: list[UnmatchedRowOut] = Field(default_factory=list)


# ---------------------------------------------------------------------
# Sponsors ("Powered by" strip)
# ---------------------------------------------------------------------

class SponsorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    logo_url: str
    link_url: Optional[str]
    display_order: int


# ---------------------------------------------------------------------
# Cosmetic shop
# ---------------------------------------------------------------------

class CosmeticItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: CosmeticCategory
    image_url: str
    price_im: int


class ManagerCosmeticOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cosmetic_item: CosmeticItemOut
    is_equipped: bool
    acquired_at: datetime


# ---------------------------------------------------------------------
# Achievements
# ---------------------------------------------------------------------

class AchievementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: str
    icon_url: str


class ManagerAchievementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    achievement: AchievementOut
    earned_at: datetime
