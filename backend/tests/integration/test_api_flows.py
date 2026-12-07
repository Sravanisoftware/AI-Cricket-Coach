import pytest
from httpx import AsyncClient

from app.rag import retriever as rag_retriever
from app.rag import vector_store as rag_vector_store
from tests.unit.test_rag_pipeline import DeterministicTestEmbeddings


async def _register_user(
    client: AsyncClient,
    *,
    email: str = "batter@cricketclub.com",
    password: str = "CricketPass123!",
    full_name: str = "Virat Tester",
    role: str = "player",
) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": full_name,
            "role": role,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.asyncio
async def test_health_live(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/health/live")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "AI Cricket Coach"


@pytest.mark.asyncio
async def test_auth_register_login_refresh_and_profile(client: AsyncClient) -> None:
    data = await _register_user(client)
    access = data["tokens"]["access_token"]
    refresh = data["tokens"]["refresh_token"]
    headers = {"Authorization": f"Bearer {access}"}

    # Duplicate email conflict
    dup = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "batter@cricketclub.com",
            "password": "CricketPass123!",
            "full_name": "Duplicate",
        },
    )
    assert dup.status_code == 409

    # Invalid login
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "batter@cricketclub.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "batter@cricketclub.com", "password": "CricketPass123!"},
    )
    assert login_resp.status_code == 200

    # Refresh token
    refresh_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert refresh_resp.status_code == 200
    assert "access_token" in refresh_resp.json()

    # Profile upsert
    prof_resp = await client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "playing_role": "batter",
            "batting_style": "left_hand",
            "bowling_style": "left_arm_orthodox",
            "experience_level": "academy",
            "age_group": "youth_u19",
            "injury_notes": "None",
            "primary_goals": "Improve cut and pull shots",
        },
    )
    assert prof_resp.status_code == 200
    assert prof_resp.json()["batting_style"] == "left_hand"


@pytest.mark.asyncio
async def test_performance_logs_and_summary(client: AsyncClient) -> None:
    data = await _register_user(client, email="allrounder@cricketclub.com")
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}

    log1 = await client.post(
        "/api/v1/performance",
        headers=headers,
        json={
            "session_date": "2026-12-01",
            "session_type": "match",
            "runs_scored": 45,
            "balls_faced": 30,
            "dismissal_type": "LBW",
            "overs_bowled": 4.0,
            "wickets_taken": 2,
            "runs_conceded": 24,
            "rpe_score": 8,
            "self_reflection": "Struggled early against inswing",
        },
    )
    assert log1.status_code == 201

    summary_resp = await client.get("/api/v1/performance/summary", headers=headers)
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["total_runs"] == 45
    assert summary["batting_strike_rate"] == 150.0
    assert summary["bowling_economy"] == 6.0
    assert "LBW" in summary["common_dismissals"]

    log_id = log1.json()["id"]
    del_resp = await client.delete(f"/api/v1/performance/{log_id}", headers=headers)
    assert del_resp.status_code == 200


@pytest.mark.asyncio
async def test_starter_quizzes_and_scoring(client: AsyncClient) -> None:
    data = await _register_user(client, email="quizzer@cricketclub.com")
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}

    list_resp = await client.get("/api/v1/quizzes", headers=headers)
    assert list_resp.status_code == 200
    quizzes = list_resp.json()
    assert len(quizzes) >= 2

    quiz = quizzes[0]
    quiz_id = quiz["id"]
    answers = [0 for _ in quiz["questions"]]
    submit_resp = await client.post(
        f"/api/v1/quizzes/{quiz_id}/submit",
        headers=headers,
        json={"answers": answers},
    )
    assert submit_resp.status_code == 200
    attempt = submit_resp.json()
    assert attempt["total_questions"] == len(quiz["questions"])
    assert len(attempt["review"]) == len(quiz["questions"])

    attempts_resp = await client.get("/api/v1/quizzes/attempts", headers=headers)
    assert attempts_resp.status_code == 200
    assert len(attempts_resp.json()) == 1


@pytest.mark.asyncio
async def test_rbac_knowledge_ingestion_and_chat_lifecycle(
    client: AsyncClient, monkeypatch, tmp_path
) -> None:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    from langchain_chroma import Chroma

    test_client = chromadb.PersistentClient(
        path=str(tmp_path / "chroma_int"),
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    test_store = Chroma(
        client=test_client,
        collection_name="test_coaching_kb",
        embedding_function=DeterministicTestEmbeddings(),
        collection_metadata={"hnsw:space": "cosine"},
    )
    monkeypatch.setattr(rag_vector_store, "get_vector_store", lambda: test_store)
    monkeypatch.setattr(
        "app.rag.ingestion.get_vector_store",
        lambda: test_store,
    )
    monkeypatch.setattr(rag_retriever, "get_vector_store", lambda: test_store)

    player = await _register_user(client, email="p1@cricketclub.com", role="player")
    p_headers = {"Authorization": f"Bearer {player['tokens']['access_token']}"}

    # Players cannot trigger admin/coach knowledge seeding
    forbidden = await client.post("/api/v1/knowledge/seed", headers=p_headers)
    assert forbidden.status_code == 403

    # Coach can upload a coaching document into ChromaDB + DB
    coach = await _register_user(client, email="coach1@cricketclub.com", role="coach")
    c_headers = {"Authorization": f"Bearer {coach['tokens']['access_token']}"}

    upload_resp = await client.post(
        "/api/v1/knowledge/upload",
        headers=c_headers,
        data={"title": "Swing Batting Drill", "category": "batting", "skill_level": "club"},
        files={
            "file": (
                "swing_drill.md",
                b"# Swing Batting Drill\nKeep your head still over the front knee against swing.",
                "text/markdown",
            )
        },
    )
    assert upload_resp.status_code == 201, upload_resp.text
    doc = upload_resp.json()
    assert doc["status"] == "indexed"
    assert doc["chunk_count"] >= 1

    # Verify retrieval returns the indexed chunk
    context_text, citations = rag_retriever.retrieve_coaching_context(
        "batting head still swing", category="batting"
    )
    assert "Swing Batting Drill" in context_text
    assert len(citations) >= 1

    # Chat session CRUD & real Gemini error handling when key is absent
    created = await client.post(
        "/api/v1/chat/sessions",
        headers=p_headers,
        json={"title": "Batting Review", "topic_category": "batting"},
    )
    assert created.status_code == 201
    session_id = created.json()["id"]

    stream_resp = await client.post(
        f"/api/v1/chat/sessions/{session_id}/stream",
        headers=p_headers,
        json={"message": "How do I play outswing better?"},
    )
    assert stream_resp.status_code == 200
    assert "event: error" in stream_resp.text
    assert "GEMINI_API_KEY" in stream_resp.text

    # Training plan generation without GEMINI_API_KEY returns 503
    plan_resp = await client.post(
        "/api/v1/training-plans/generate",
        headers=p_headers,
        json={"focus_area": "Pace bowling accuracy", "days_per_week": 4},
    )
    assert plan_resp.status_code == 503
