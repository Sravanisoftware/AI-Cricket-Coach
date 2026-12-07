from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge_document import KnowledgeDocument


class KnowledgeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_hash(self, file_hash: str) -> KnowledgeDocument | None:
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.file_hash == file_hash)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, doc_id: UUID) -> KnowledgeDocument | None:
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self) -> list[KnowledgeDocument]:
        stmt = select(KnowledgeDocument).order_by(desc(KnowledgeDocument.created_at))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, data: dict) -> KnowledgeDocument:
        doc = KnowledgeDocument(**data)
        self.session.add(doc)
        await self.session.commit()
        await self.session.refresh(doc)
        return doc

    async def update_status(
        self,
        doc: KnowledgeDocument,
        *,
        status: str,
        chunk_count: int | None = None,
        error_message: str | None = None,
    ) -> KnowledgeDocument:
        doc.status = status
        if chunk_count is not None:
            doc.chunk_count = chunk_count
        doc.error_message = error_message
        await self.session.commit()
        await self.session.refresh(doc)
        return doc

    async def delete(self, doc: KnowledgeDocument) -> None:
        await self.session.delete(doc)
        await self.session.commit()
