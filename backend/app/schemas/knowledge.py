from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    source_type: str
    category: str
    skill_level: str
    file_name: str
    file_hash: str
    chunk_count: int
    status: str
    error_message: str | None
    uploaded_by: UUID | None
    created_at: datetime
    updated_at: datetime


class KnowledgeSeedResponse(BaseModel):
    indexed_count: int
    skipped_count: int
    documents: list[KnowledgeDocumentResponse]
