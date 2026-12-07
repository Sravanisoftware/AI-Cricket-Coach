import chromadb
import pytest
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

from app.rag.ingestion import chunk_coaching_text, compute_sha256, extract_text_from_bytes


class DeterministicTestEmbeddings(Embeddings):
    """Lightweight deterministic embeddings for offline unit-testing ChromaDB wiring."""

    def _embed(self, text: str) -> list[float]:
        # Simple 8-dim normalized bag-of-keywords projection for unit tests
        keywords = ["batting", "stance", "swing", "pace", "spin", "lbw", "fitness", "drill"]
        lower = text.lower()
        vec = [float(lower.count(kw) + 0.1) for kw in keywords]
        norm = sum(v * v for v in vec) ** 0.5
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def test_extract_text_and_sha256() -> None:
    content = b"# Batting Guide\nKeep your head still over your front knee."
    text, source_type = extract_text_from_bytes("batting.md", content)
    assert source_type == "markdown"
    assert "head still" in text
    assert len(compute_sha256(content)) == 64

    with pytest.raises(ValueError):
        extract_text_from_bytes("video.mp4", b"binary")


def test_chunking_preserves_metadata_and_chroma_retrieval(tmp_path) -> None:
    sample_text = (
        "## Stance & Head Alignment\n"
        "Keep your head still over the front knee when facing swing bowling.\n\n"
        "## Pace Bowling Brace\n"
        "Brace the front knee at front-foot contact to maximize pace and seam control."
    )
    chunks = chunk_coaching_text(
        text=sample_text,
        document_id="doc-1",
        title="Test Coaching Guide",
        category="batting",
        skill_level="club",
        file_name="test.md",
    )
    assert len(chunks) >= 1
    assert chunks[0].metadata["document_id"] == "doc-1"
    assert chunks[0].metadata["category"] == "batting"

    client = chromadb.PersistentClient(
        path=str(tmp_path / "chroma"),
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    store = Chroma(
        client=client,
        collection_name="test_kb",
        embedding_function=DeterministicTestEmbeddings(),
        collection_metadata={"hnsw:space": "cosine"},
    )
    store.add_documents(chunks, ids=[f"c-{i}" for i in range(len(chunks))])
    results = store.similarity_search_with_relevance_scores(
        "batting stance head alignment swing", k=2, filter={"category": "batting"}
    )
    assert len(results) >= 1
    assert results[0][0].metadata["title"] == "Test Coaching Guide"
