from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db_session
from app.models.knowledge_document import KnowledgeDocument
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.knowledge import KnowledgeDocumentResponse, KnowledgeSeedResponse
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


@router.get("", response_model=list[KnowledgeDocumentResponse])
async def list_knowledge_documents(
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[KnowledgeDocument]:
    return await KnowledgeService(session).list_documents()


@router.post("/upload", response_model=KnowledgeDocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    category: str = Form(default="general"),
    skill_level: str = Form(default="all"),
    current_user: User = Depends(require_roles("coach", "admin")),
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeDocument:
    raw_bytes = await file.read()
    doc, _ = await KnowledgeService(session).ingest_bytes(
        file_name=file.filename or "document.txt",
        raw_bytes=raw_bytes,
        title=title,
        category=category,
        skill_level=skill_level,
        uploaded_by=current_user.id,
    )
    return doc


@router.post("/seed", response_model=KnowledgeSeedResponse)
async def seed_curated_knowledge(
    current_user: User = Depends(require_roles("coach", "admin")),
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeSeedResponse:
    indexed, skipped, docs = await KnowledgeService(session).seed_curated_knowledge_base(
        uploaded_by=current_user.id
    )
    return KnowledgeSeedResponse(
        indexed_count=indexed,
        skipped_count=skipped,
        documents=[KnowledgeDocumentResponse.model_validate(d) for d in docs],
    )


@router.delete("/{doc_id}", response_model=MessageResponse)
async def delete_knowledge_document(
    doc_id: UUID,
    _: User = Depends(require_roles("coach", "admin")),
    session: AsyncSession = Depends(get_db_session),
) -> MessageResponse:
    await KnowledgeService(session).delete_document(doc_id)
    return MessageResponse(message="Knowledge document removed from database and vector store.")
