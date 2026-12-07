from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

PlayingRole = Literal["batter", "pace_bowler", "spin_bowler", "wicketkeeper", "all_rounder"]
BattingStyle = Literal["right_hand", "left_hand"]
ExperienceLevel = Literal["beginner", "club", "academy", "semi_pro", "professional"]
AgeGroup = Literal["junior_u15", "youth_u19", "adult", "masters"]


class PlayerProfileUpsert(BaseModel):
    playing_role: PlayingRole = "all_rounder"
    batting_style: BattingStyle = "right_hand"
    bowling_style: str = Field(default="right_arm_medium", min_length=2, max_length=50)
    experience_level: ExperienceLevel = "club"
    age_group: AgeGroup = "adult"
    injury_notes: str | None = Field(default=None, max_length=1000)
    primary_goals: str | None = Field(default=None, max_length=1000)


class PlayerProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    playing_role: str
    batting_style: str
    bowling_style: str
    experience_level: str
    age_group: str
    injury_notes: str | None
    primary_goals: str | None
    created_at: datetime
    updated_at: datetime
