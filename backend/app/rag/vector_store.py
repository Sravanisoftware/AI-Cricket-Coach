import math
from uuid import UUID

from langchain_core.documents import Document
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.knowledge_chunk import KnowledgeChunk

logger = get_logger(__name__)


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _dialect_name(session: AsyncSession) -> str:
    bind = session.get_bind()
    return bind.dialect.name if bind is not None else "sqlite"


async def upsert_document_chunks(
    session: AsyncSession,
    *,
    document_id: UUID,
    chunks: list[Document],
    embeddings: list[list[float]],
) -> int:
    """Replace all chunks for document_id in knowledge_chunks with fresh embeddings."""
    await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document_id))

    for doc, vector in zip(chunks, embeddings, strict=True):
        meta = doc.metadata or {}
        session.add(
            KnowledgeChunk(
                document_id=document_id,
                chunk_index=int(meta["chunk_index"]),
                content=doc.page_content,
                title=str(meta.get("title", "Coaching Manual"))[:200],
                category=str(meta.get("category", "general"))[:50],
                skill_level=str(meta.get("skill_level", "all"))[:30],
                file_name=str(meta.get("file_name", "document.txt"))[:255],
                embedding=vector,
            )
        )

    await session.commit()
    return len(chunks)


async def delete_document_vectors(session: AsyncSession, document_id: UUID) -> None:
    """Remove all vector chunks belonging to a specific knowledge document."""
    await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document_id))
    await session.commit()


async def search_similar_chunks(
    session: AsyncSession,
    query_embedding: list[float],
    *,
    k: int = 5,
    category: str | None = None,
) -> list[tuple[KnowledgeChunk, float]]:
    """
    Search knowledge_chunks using cosine similarity.
    Uses pgvector <=> cosine distance on PostgreSQL and Python cosine similarity on SQLite.
    """
    if _dialect_name(session) == "postgresql":
        distance_expr = KnowledgeChunk.embedding.cosine_distance(query_embedding)
        stmt = select(KnowledgeChunk, (1.0 - distance_expr).label("similarity"))
        if category and category != "general":
            stmt = stmt.where(KnowledgeChunk.category == category)
        stmt = stmt.order_by(distance_expr.asc()).limit(k)
        rows = (await session.execute(stmt)).all()
        return [(chunk, float(score)) for chunk, score in rows]

    # SQLite fallback for offline automated tests
    stmt = select(KnowledgeChunk)
    if category and category != "general":
        stmt = stmt.where(KnowledgeChunk.category == category)
    chunks = (await session.execute(stmt)).scalars().all()
    scored = [(chunk, _cosine_similarity(query_embedding, chunk.embedding)) for chunk in chunks]
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:k]


async def check_vector_store_health(session: AsyncSession) -> tuple[bool, int]:
    """Verify pgvector availability (on PostgreSQL) and return (is_healthy, chunk_count)."""
    try:
        if _dialect_name(session) == "postgresql":
            ext = await session.execute(
                text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            )
            if ext.scalar_one_or_none() is None:
                return False, 0
        count_res = await session.execute(select(func.count(KnowledgeChunk.id)))
        return True, int(count_res.scalar_one() or 0)
    except Exception as exc:
        logger.error("Vector store health check failed", extra={"extra_data": {"error": str(exc)}})
        return False, 0
