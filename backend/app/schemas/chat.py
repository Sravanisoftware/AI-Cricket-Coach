from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TopicCategory = Literal[
    "general",
    "batting",
    "pace_bowling",
    "spin_bowling",
    "wicketkeeping",
    "fielding",
    "fitness",
    "tactics",
    "mental",
]


class SourceCitation(BaseModel):
    document_id: str | None = None
    title: str
    category: str
    skill_level: str | None = None
    excerpt: str
    score: float | None = None


class ChatSessionCreate(BaseModel):
    title: str = Field(default="Coaching Session", min_length=2, max_length=200)
    topic_category: TopicCategory = "general"


class ChatPromptRequest(BaseModel):
    message: str = Field(min_length=2, max_length=3000)
    topic_category: TopicCategory | None = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    sender: str
    content: str
    retrieved_sources: list[dict[str, Any]] | None
    token_usage: dict[str, Any] | None
    created_at: datetime


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    topic_category: str
    created_at: datetime
    updated_at: datetime


class ChatSessionDetailResponse(ChatSessionResponse):
    messages: list[ChatMessageResponse] = []
