from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

QuizCategory = Literal[
    "batting",
    "pace_bowling",
    "spin_bowling",
    "fielding",
    "tactics",
    "laws_of_cricket",
    "fitness",
]


class QuizGenerateRequest(BaseModel):
    category: QuizCategory = "batting"
    difficulty: Literal["beginner", "club", "academy", "professional"] = "club"
    num_questions: int = Field(default=5, ge=3, le=10)


class QuizQuestionSchema(BaseModel):
    id: int
    question: str
    options: list[str]
    correct_index: int
    explanation: str
    source_title: str | None = None


class QuizQuestionPublic(BaseModel):
    """Question view before submission (omits answer key)."""

    id: int
    question: str
    options: list[str]


class QuizResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    category: str
    difficulty: str
    questions: list[QuizQuestionPublic]
    created_at: datetime


class QuizSubmitRequest(BaseModel):
    answers: list[int] = Field(min_length=1)


class QuizQuestionReview(BaseModel):
    id: int
    question: str
    options: list[str]
    selected_index: int
    correct_index: int
    is_correct: bool
    explanation: str
    source_title: str | None = None


class QuizAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quiz_id: UUID
    score: int
    total_questions: int
    percentage: float
    review: list[QuizQuestionReview]
    created_at: datetime


class QuizAttemptSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quiz_id: UUID
    quiz_title: str
    category: str
    score: int
    total_questions: int
    created_at: datetime
