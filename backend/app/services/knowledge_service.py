import re
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException, NotFoundException
from app.core.logging import get_logger
from app.models.knowledge_document import KnowledgeDocument
from app.rag.ingestion import (
    SUPPORTED_EXTENSIONS,
    chunk_coaching_text,
    compute_sha256,
    extract_text_from_bytes,
    index_document_chunks,
)
from app.rag.vector_store import check_vector_store_health, delete_document_vectors
from app.repositories.knowledge_repo import KnowledgeRepository

logger = get_logger(__name__)


def _infer_metadata_from_markdown(text: str, filename: str) -> tuple[str, str, str]:
    """Extract Title, Category, and Skill Level headers from curated markdown files."""
    title = Path(filename).stem.replace("_", " ").title()
    category = "general"
    skill_level = "all"

    for line in text.splitlines()[:10]:
        if line.startswith("# "):
            title = line[2:].strip()
        elif match := re.match(r"^Category:\s*(.+)$", line.strip(), re.IGNORECASE):
            category = match.group(1).strip().lower()
        elif match := re.match(r"^Skill Level:\s*(.+)$", line.strip(), re.IGNORECASE):
            skill_level = match.group(1).strip().lower()
    return title, category, skill_level


class KnowledgeService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = KnowledgeRepository(session)
        self.settings = get_settings()

    async def list_documents(self) -> list[KnowledgeDocument]:
        return await self.repo.list_all()

    async def ingest_bytes(
        self,
        *,
        file_name: str,
        raw_bytes: bytes,
        title: str | None = None,
        category: str = "general",
        skill_level: str = "all",
        uploaded_by: UUID | None = None,
    ) -> tuple[KnowledgeDocument, bool]:
        """Ingest a file into PostgreSQL metadata and ChromaDB vectors. Returns (doc, is_duplicate)."""
        max_bytes = self.settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(raw_bytes) > max_bytes:
            raise AppException(
                f"File exceeds maximum size of {self.settings.MAX_UPLOAD_SIZE_MB} MB.",
                code="FILE_TOO_LARGE",
            )

        file_hash = compute_sha256(raw_bytes)
        existing = await self.repo.get_by_hash(file_hash)
        if existing is not None:
            return existing, True

        try:
            text, source_type = extract_text_from_bytes(file_name, raw_bytes)
        except ValueError as exc:
            raise AppException(str(exc), code="UNSUPPORTED_FILE_TYPE") from exc

        if not text:
            raise AppException("Uploaded document contains no extractable text.", code="EMPTY_DOCUMENT")

        doc_title = title.strip() if title else Path(file_name).stem.replace("_", " ").title()
        doc = await self.repo.create(
            {
                "title": doc_title,
                "source_type": source_type,
                "category": category.lower().strip(),
                "skill_level": skill_level.lower().strip(),
                "file_name": file_name,
                "file_hash": file_hash,
                "chunk_count": 0,
                "status": "pending",
                "uploaded_by": uploaded_by,
            }
        )

        try:
            chunks = chunk_coaching_text(
                text=text,
                document_id=str(doc.id),
                title=doc.title,
                category=doc.category,
                skill_level=doc.skill_level,
                file_name=doc.file_name,
            )
            chunk_count = await index_document_chunks(self.repo.session, chunks, doc.id)
            doc = await self.repo.update_status(doc, status="indexed", chunk_count=chunk_count)
            return doc, False
        except Exception as exc:
            logger.exception("Vector indexing failed", extra={"extra_data": {"doc_id": str(doc.id)}})
            await self.repo.update_status(doc, status="failed", error_message=str(exc))
            raise AppException(
                "Failed to index document embeddings.",
                code="INDEXING_FAILED",
                status_code=500,
                details=str(exc),
            ) from exc

    async def seed_curated_knowledge_base(
        self, uploaded_by: UUID | None = None
    ) -> tuple[int, int, list[KnowledgeDocument]]:
        """Index all curated documents in backend/knowledge_base if not already indexed."""
        kb_dir = self.settings.knowledge_base_path
        if not kb_dir.exists():
            return 0, 0, []

        if not self.settings.is_gemini_configured:
            logger.warning("Skipping knowledge base vector seeding: GEMINI_API_KEY is not configured")
            return 0, 0, []

        vector_ok, existing_vectors = await check_vector_store_health(self.repo.session)
        force_reindex_vectors = vector_ok and existing_vectors == 0

        indexed = 0
        skipped = 0
        docs: list[KnowledgeDocument] = []

        for file_path in sorted(kb_dir.iterdir()):
            if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            raw_bytes = file_path.read_bytes()
            text_preview = raw_bytes.decode("utf-8", errors="replace")
            title, category, skill_level = _infer_metadata_from_markdown(
                text_preview, file_path.name
            )
            doc, was_duplicate = await self.ingest_bytes(
                file_name=file_path.name,
                raw_bytes=raw_bytes,
                title=title,
                category=category,
                skill_level=skill_level,
                uploaded_by=uploaded_by,
            )
            if was_duplicate and force_reindex_vectors:
                text, _ = extract_text_from_bytes(file_path.name, raw_bytes)
                chunks = chunk_coaching_text(
                    text=text,
                    document_id=str(doc.id),
                    title=doc.title,
                    category=doc.category,
                    skill_level=doc.skill_level,
                    file_name=doc.file_name,
                )
                chunk_count = await index_document_chunks(self.repo.session, chunks, doc.id)
                doc = await self.repo.update_status(doc, status="indexed", chunk_count=chunk_count)
                indexed += 1
            elif was_duplicate:
                skipped += 1
            else:
                indexed += 1
            docs.append(doc)

        return indexed, skipped, docs

    async def delete_document(self, doc_id: UUID) -> None:
        doc = await self.repo.get_by_id(doc_id)
        if doc is None:
            raise NotFoundException("Knowledge document not found.")
        await delete_document_vectors(self.repo.session, doc.id)
        await self.repo.delete(doc)
