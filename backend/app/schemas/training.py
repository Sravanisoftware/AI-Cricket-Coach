from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TrainingPlanGenerateRequest(BaseModel):
    focus_area: str = Field(min_length=3, max_length=80)
    days_per_week: int = Field(default=5, ge=2, le=7)
    session_duration_mins: int = Field(default=60, ge=20, le=180)
    additional_context: str | None = Field(default=None, max_length=600)


class DrillUpdateRequest(BaseModel):
    is_completed: bool
    player_feedback: str | None = Field(default=None, max_length=600)


class TrainingPlanStatusUpdate(BaseModel):
    status: Literal["active", "completed", "archived"]


class TrainingDrillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    plan_id: UUID
    day_number: int
    title: str
    category: str
    instructions: str
    duration_mins: int
    is_completed: bool
    completed_at: datetime | None
    player_feedback: str | None


class TrainingPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    player_id: UUID
    title: str
    focus_area: str
    start_date: date
    end_date: date
    status: str
    ai_rationale: str | None
    created_at: datetime
    drills: list[TrainingDrillResponse] = []
