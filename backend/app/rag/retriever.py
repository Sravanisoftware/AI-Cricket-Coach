from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.embeddings import embed_query_text
from app.rag.vector_store import search_similar_chunks

logger = get_logger(__name__)


async def retrieve_coaching_context(
    session: AsyncSession,
    query: str,
    *,
    category: str | None = None,
    top_k: int | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """
    Retrieve relevant cricket coaching passages from pgvector.
    Uses category filter when specified and falls back to unfiltered search if results are sparse.
    """
    settings = get_settings()
    k = top_k or settings.RAG_TOP_K

    try:
        query_embedding = await embed_query_text(query)
    except Exception as exc:
        logger.warning(
            "Query embedding failed; returning empty RAG context",
            extra={"extra_data": {"error": str(exc)}},
        )
        return "", []

    results = []
    if category and category != "general":
        try:
            results = await search_similar_chunks(
                session, query_embedding, k=k, category=category
            )
        except Exception as exc:
            logger.warning(
                "Filtered vector search failed, falling back to unfiltered",
                extra={"extra_data": {"error": str(exc)}},
            )

    if len(results) < 2:
        try:
            unfiltered = await search_similar_chunks(
                session, query_embedding, k=k, category=None
            )
            seen_keys = {(chunk.document_id, chunk.chunk_index) for chunk, _ in results}
            for chunk, score in unfiltered:
                key = (chunk.document_id, chunk.chunk_index)
                if key not in seen_keys:
                    results.append((chunk, score))
                    seen_keys.add(key)
        except Exception as exc:
            logger.error(
                "Unfiltered vector search failed",
                extra={"extra_data": {"error": str(exc)}},
            )
            return "", []

    filtered = [
        (chunk, score)
        for chunk, score in sorted(results, key=lambda item: item[1], reverse=True)
        if score >= settings.RAG_SCORE_THRESHOLD
    ][:k]

    if not filtered:
        return "", []

    context_blocks: list[str] = []
    citations: list[dict[str, Any]] = []
    for idx, (chunk, score) in enumerate(filtered, start=1):
        excerpt = chunk.content.strip()
        context_blocks.append(
            f"[Source {idx}] Title: {chunk.title} | Category: {chunk.category} | "
            f"Relevance: {score:.2f}\n{excerpt}"
        )
        citations.append(
            {
                "document_id": str(chunk.document_id),
                "title": chunk.title,
                "category": chunk.category,
                "skill_level": chunk.skill_level,
                "excerpt": excerpt[:280] + ("..." if len(excerpt) > 280 else ""),
                "score": round(float(score), 3),
            }
        )

    return "\n\n---\n\n".join(context_blocks), citations
