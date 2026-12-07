import pytest

from app.rag import embeddings as embeddings_module
from app.rag.retriever import retrieve_coaching_context
from app.services.knowledge_service import KnowledgeService
from tests.unit.test_rag_pipeline import DeterministicTestEmbeddings


@pytest.mark.asyncio
async def test_curated_kb_retrieval_across_all_cricket_categories(
    db_session, monkeypatch
) -> None:
    """
    Seed all 7 curated cricket guides and verify domain retrieval & citations across
    batting, pace bowling, spin bowling, fielding, tactics, fitness, and cricket laws.
    """
    monkeypatch.setattr(
        embeddings_module, "get_embedding_model", lambda: DeterministicTestEmbeddings()
    )
    # Bypass GEMINI_API_KEY check in seed_curated_knowledge_base for offline test run
    service = KnowledgeService(db_session)
    monkeypatch.setattr(type(service.settings), "is_gemini_configured", property(lambda _s: True))

    indexed, skipped, docs = await service.seed_curated_knowledge_base()
    assert indexed == 7
    assert skipped == 0
    assert len(docs) == 7

    domain_queries = [
        ("batting", "batting stance swing", "Batting Fundamentals"),
        ("pace_bowling", "pace outswinger seam", "Pace Bowling"),
        ("spin_bowling", "spin googly drift", "Spin Bowling"),
        ("fielding", "catching wicketkeeping", "Fielding Excellence"),
        ("tactics", "powerplay match tactics", "Match Tactics"),
        ("fitness", "fitness hamstring prehab", "Cricket Fitness"),
        ("laws_of_cricket", "lbw leg stump", "Laws of Cricket"),
    ]

    for category, query, expected_title_fragment in domain_queries:
        context, citations = await retrieve_coaching_context(
            db_session, query, category=category, top_k=3
        )
        assert citations, f"Expected citations for category={category}"
        assert expected_title_fragment in context
        assert citations[0]["category"] == category
        assert citations[0]["title"]
        assert citations[0]["excerpt"]
        assert citations[0]["score"] >= 0.30
