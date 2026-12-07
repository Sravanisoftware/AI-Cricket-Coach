from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

SessionType = Literal["match", "nets", "fitness", "skill_drill"]


class PerformanceLogCreate(BaseModel):
    session_date: date
    session_type: SessionType = "nets"
    runs_scored: int | None = Field(default=None, ge=0, le=500)
    balls_faced: int | None = Field(default=None, ge=0, le=1000)
    dismissal_type: str | None = Field(default=None, max_length=60)
    overs_bowled: float | None = Field(default=None, ge=0.0, le=60.0)
    wickets_taken: int | None = Field(default=None, ge=0, le=10)
    runs_conceded: int | None = Field(default=None, ge=0, le=500)
    rpe_score: int | None = Field(default=None, ge=1, le=10)
    self_reflection: str | None = Field(default=None, max_length=1500)
    extra_metrics: dict[str, Any] | None = None


class PerformanceLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    player_id: UUID
    session_date: date
    session_type: str
    runs_scored: int | None
    balls_faced: int | None
    dismissal_type: str | None
    overs_bowled: float | None
    wickets_taken: int | None
    runs_conceded: int | None
    rpe_score: int | None
    self_reflection: str | None
    extra_metrics: dict[str, Any] | None
    created_at: datetime


class PerformanceSummaryResponse(BaseModel):
    total_sessions: int
    total_runs: int
    total_balls_faced: int
    batting_strike_rate: float | None
    total_overs: float
    total_wickets: int
    bowling_economy: float | None
    average_rpe: float | None
    common_dismissals: list[str]
    recent_notes: list[str]
