from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.vector_store import get_vector_store

logger = get_logger(__name__)


def retrieve_coaching_context(
    query: str,
    *,
    category: str | None = None,
    top_k: int | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """
    Retrieve relevant cricket coaching passages from ChromaDB.
    Uses category filter when specified and falls back to unfiltered search if results are sparse.
    """
    settings = get_settings()
    k = top_k or settings.RAG_TOP_K
    vector_store = get_vector_store()

    results = []
    if category and category != "general":
        try:
            results = vector_store.similarity_search_with_relevance_scores(
                query=query,
                k=k,
                filter={"category": category},
            )
        except Exception as exc:
            logger.warning(
                "Filtered vector search failed, falling back to unfiltered",
                extra={"extra_data": {"error": str(exc)}},
            )

    if len(results) < 2:
        try:
            unfiltered = vector_store.similarity_search_with_relevance_scores(query=query, k=k)
            seen_keys = {
                (doc.metadata.get("document_id"), doc.metadata.get("chunk_index"))
                for doc, _ in results
            }
            for doc, score in unfiltered:
                key = (doc.metadata.get("document_id"), doc.metadata.get("chunk_index"))
                if key not in seen_keys:
                    results.append((doc, score))
                    seen_keys.add(key)
        except Exception as exc:
            logger.error(
                "Unfiltered vector search failed",
                extra={"extra_data": {"error": str(exc)}},
            )
            return "", []

    # Filter out low-confidence matches while preserving top hits if borderline
    filtered = [
        (doc, score)
        for doc, score in sorted(results, key=lambda item: item[1], reverse=True)
        if score >= settings.RAG_SCORE_THRESHOLD
    ][:k]

    if not filtered:
        return "", []

    context_blocks: list[str] = []
    citations: list[dict[str, Any]] = []
    for idx, (doc, score) in enumerate(filtered, start=1):
        meta = doc.metadata or {}
        title = str(meta.get("title", "Coaching Manual"))
        doc_category = str(meta.get("category", "general"))
        skill_level = str(meta.get("skill_level", "all"))
        doc_id = str(meta.get("document_id", ""))
        excerpt = doc.page_content.strip()

        context_blocks.append(
            f"[Source {idx}] Title: {title} | Category: {doc_category} | Relevance: {score:.2f}\n{excerpt}"
        )
        citations.append(
            {
                "document_id": doc_id or None,
                "title": title,
                "category": doc_category,
                "skill_level": skill_level,
                "excerpt": excerpt[:280] + ("..." if len(excerpt) > 280 else ""),
                "score": round(float(score), 3),
            }
        )

    return "\n\n---\n\n".join(context_blocks), citations
