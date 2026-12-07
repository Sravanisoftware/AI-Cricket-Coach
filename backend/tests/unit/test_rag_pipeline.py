from uuid import uuid4

import pytest

from app.core.config import Settings
from app.core.exceptions import AIServiceUnavailableException
from app.models.knowledge_document import KnowledgeDocument
from app.rag import embeddings as embeddings_module
from app.rag.ingestion import (
    chunk_coaching_text,
    compute_sha256,
    extract_text_from_bytes,
    index_document_chunks,
)
from app.rag.retriever import retrieve_coaching_context
from app.rag.vector_store import check_vector_store_health, delete_document_vectors


class DeterministicTestEmbeddings:
    """Lightweight deterministic 10-dim embeddings for offline pgvector/SQLite RAG tests."""

    KEYWORDS = [
        "batting",
        "stance",
        "swing",
        "outswinger",
        "pace",
        "spin",
        "googly",
        "catching",
        "powerplay",
        "lbw",
        "fitness",
        "hamstring",
    ]

    def _embed(self, text: str) -> list[float]:
        lower = text.lower()
        vec = [float(lower.count(kw) + 0.05) for kw in self.KEYWORDS]
        norm = sum(v * v for v in vec) ** 0.5
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str], **_kwargs) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str, **_kwargs) -> list[float]:
        return self._embed(text)


def test_extract_text_and_sha256() -> None:
    content = b"# Batting Guide\nKeep your head still over your front knee."
    text, source_type = extract_text_from_bytes("batting.md", content)
    assert source_type == "markdown"
    assert "head still" in text
    assert len(compute_sha256(content)) == 64

    with pytest.raises(ValueError):
        extract_text_from_bytes("video.mp4", b"binary")


def test_neon_database_url_normalization() -> None:
    neon_url = (
        "postgresql://user:pass@ep-cool-host.us-east-2.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    settings = Settings(DATABASE_URL=neon_url)
    assert settings.DATABASE_URL.startswith("postgresql+asyncpg://")
    assert "ssl=require" in settings.DATABASE_URL
    assert "sslmode=" not in settings.DATABASE_URL
    assert "channel_binding" not in settings.DATABASE_URL

    heroku_url = "postgres://user:pass@host.example.com:5432/db"
    assert Settings(DATABASE_URL=heroku_url).DATABASE_URL.startswith("postgresql+asyncpg://")


@pytest.mark.asyncio
async def test_chunking_indexing_retrieval_and_deletion(db_session, monkeypatch) -> None:
    monkeypatch.setattr(
        embeddings_module, "get_embedding_model", lambda: DeterministicTestEmbeddings()
    )

    doc = KnowledgeDocument(
        id=uuid4(),
        title="Test Batting & Pace Guide",
        source_type="markdown",
        category="batting",
        skill_level="club",
        file_name="test.md",
        file_hash=compute_sha256(b"test-doc-1"),
        chunk_count=0,
        status="indexed",
    )
    db_session.add(doc)
    await db_session.commit()

    sample_text = (
        "## Stance & Head Alignment\n"
        "Batting stance: keep your head still over the front knee when facing swing bowling.\n\n"
        "## Pace Bowling Brace\n"
        "Brace the front knee at front-foot contact to maximize pace and outswinger control."
    )
    chunks = chunk_coaching_text(
        text=sample_text,
        document_id=str(doc.id),
        title=doc.title,
        category=doc.category,
        skill_level=doc.skill_level,
        file_name=doc.file_name,
    )
    assert len(chunks) >= 1
    assert chunks[0].metadata["document_id"] == str(doc.id)
    assert chunks[0].metadata["category"] == "batting"

    indexed = await index_document_chunks(db_session, chunks, doc.id)
    assert indexed == len(chunks)

    healthy, total_chunks = await check_vector_store_health(db_session)
    assert healthy is True
    assert total_chunks == len(chunks)

    context, citations = await retrieve_coaching_context(
        db_session, "batting stance swing", category="batting", top_k=2
    )
    assert "Test Batting & Pace Guide" in context
    assert len(citations) >= 1
    assert citations[0]["category"] == "batting"

    await delete_document_vectors(db_session, doc.id)
    _, after_delete = await check_vector_store_health(db_session)
    assert after_delete == 0


@pytest.mark.asyncio
async def test_embedding_task_types_retry_and_auth_fail_fast(monkeypatch) -> None:
    recorded_calls: list[dict] = []

    class FlakyEmbeddingModel:
        def __init__(self) -> None:
            self.attempts = 0

        def embed_documents(self, texts: list[str], **kwargs) -> list[list[float]]:
            self.attempts += 1
            recorded_calls.append({"method": "embed_documents", "kwargs": kwargs})
            if self.attempts == 1:
                raise RuntimeError("429 RESOURCE_EXHAUSTED: rate limit")
            return [[0.1] * 768 for _ in texts]

        def embed_query(self, _text: str, **kwargs) -> list[float]:
            recorded_calls.append({"method": "embed_query", "kwargs": kwargs})
            return [0.2] * 768

    async def fake_sleep(_delay: float) -> None:
        return None

    monkeypatch.setattr(embeddings_module.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(embeddings_module, "get_embedding_model", lambda: FlakyEmbeddingModel())

    vecs = await embeddings_module.embed_document_chunks(["chunk one"])
    assert len(vecs) == 1
    assert len(vecs[0]) == 768
    q_vec = await embeddings_module.embed_query_text("batting tip")
    assert len(q_vec) == 768

    assert recorded_calls[0]["kwargs"]["task_type"] == "RETRIEVAL_DOCUMENT"
    assert recorded_calls[0]["kwargs"]["output_dimensionality"] == 768
    assert recorded_calls[-1]["kwargs"]["task_type"] == "RETRIEVAL_QUERY"
    assert recorded_calls[-1]["kwargs"]["output_dimensionality"] == 768

    # Auth error must NOT be retried
    auth_attempts = {"count": 0}

    class AuthFailModel:
        def embed_query(self, _text: str, **_kwargs):
            auth_attempts["count"] += 1
            raise RuntimeError("403 PERMISSION_DENIED: API key not valid")

    monkeypatch.setattr(embeddings_module, "get_embedding_model", lambda: AuthFailModel())
    with pytest.raises(AIServiceUnavailableException):
        await embeddings_module.embed_query_text("test")
    assert auth_attempts["count"] == 1
