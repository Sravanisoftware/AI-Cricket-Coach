from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessageChunk

from app.core.config import Settings
from app.core.exceptions import AIServiceUnavailableException
from app.rag import chain as chain_module
from app.rag.chain import (
    GeminiCoachEngine,
    GeneratedDrillItem,
    GeneratedTrainingPlanSchema,
    is_auth_or_key_error,
    is_retryable_gemini_error,
    sanitize_error_message,
)
from app.services.chat_service import ChatService


def _test_settings(**overrides) -> Settings:
    defaults = {
        "ENVIRONMENT": "test",
        "GEMINI_API_KEY": "AIzaSyTestFakeKey1234567890",
        "GEMINI_MODEL": "gemini-3.5-flash-lite",
        "GEMINI_FALLBACK_MODEL": "gemini-3.5-flash",
        "GEMINI_MAX_RETRIES": 2,
        "GEMINI_RETRY_BASE_SECONDS": 0.5,
        "GEMINI_RETRY_MAX_SECONDS": 2.0,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_error_classification_and_key_sanitization() -> None:
    auth_err = RuntimeError("401 UNAUTHENTICATED: API_KEY_INVALID for AIzaSyTestSecretKey123456")
    assert is_auth_or_key_error(auth_err) is True
    assert is_retryable_gemini_error(auth_err) is False

    busy_err = RuntimeError("503 UNAVAILABLE: This model is currently experiencing high demand.")
    assert is_auth_or_key_error(busy_err) is False
    assert is_retryable_gemini_error(busy_err) is True

    rate_err = RuntimeError("429 RESOURCE_EXHAUSTED: Rate limit exceeded")
    assert is_retryable_gemini_error(rate_err) is True

    sanitized = sanitize_error_message(
        RuntimeError("Failed with key=AIzaSyTestSecretKey123456 and Bearer tok_abc123"),
        api_key="AIzaSyTestSecretKey123456",
    )
    assert "AIzaSyTestSecretKey123456" not in sanitized
    assert "tok_abc123" not in sanitized
    assert "[REDACTED]" in sanitized


@pytest.mark.asyncio
async def test_stream_retries_on_503_and_429_with_exponential_backoff(monkeypatch) -> None:
    engine = GeminiCoachEngine()
    engine.settings = _test_settings()

    sleep_calls: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    monkeypatch.setattr(chain_module.asyncio, "sleep", fake_sleep)

    attempts = {"count": 0, "models": []}

    class FakeLLM:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            attempts["count"] += 1
            attempts["models"].append(self.model_name)
            if attempts["count"] == 1:
                raise RuntimeError("503 UNAVAILABLE: high demand")
            if attempts["count"] == 2:
                raise RuntimeError("429 RESOURCE_EXHAUSTED: rate limit")
            yield AIMessageChunk(content="Keep your head ")
            yield AIMessageChunk(content="still over the front knee.")

    monkeypatch.setattr(engine, "_build_llm", lambda model_name=None, **_: FakeLLM(model_name))

    chunks = []
    async for token in engine.stream_coaching_response(
        user_message="How do I stop falling over?",
        player_profile_text="Role: batter",
        performance_summary_text="Runs: 45",
        retrieved_context="[Source 1] Batting Guide",
        chat_history=[],
    ):
        chunks.append(token)

    assert "".join(chunks) == "Keep your head still over the front knee."
    assert attempts["count"] == 3
    assert attempts["models"] == [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
    ]
    assert sleep_calls == [0.5, 1.0]


@pytest.mark.asyncio
async def test_stream_falls_back_to_verified_model_when_primary_exhausts_retries(
    monkeypatch,
) -> None:
    engine = GeminiCoachEngine()
    engine.settings = _test_settings(GEMINI_MAX_RETRIES=1)

    sleep_calls: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    monkeypatch.setattr(chain_module.asyncio, "sleep", fake_sleep)

    called_models: list[str] = []

    class FakeLLM:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            called_models.append(self.model_name)
            if self.model_name == "gemini-3.5-flash-lite":
                raise RuntimeError("503 UNAVAILABLE: high demand")
            yield AIMessageChunk(content=[{"type": "text", "text": "Fallback coaching tip."}])

    monkeypatch.setattr(engine, "_build_llm", lambda model_name=None, **_: FakeLLM(model_name))

    chunks = []
    async for token in engine.stream_coaching_response(
        user_message="Outswing drill?",
        player_profile_text="Role: pace_bowler",
        performance_summary_text="Overs: 4",
        retrieved_context="[Source 1] Pace Guide",
        chat_history=[],
    ):
        chunks.append(token)

    assert "".join(chunks) == "Fallback coaching tip."
    assert called_models == [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
    ]
    assert sleep_calls == [0.5]


@pytest.mark.asyncio
async def test_auth_error_is_never_retried_and_never_uses_fallback(monkeypatch) -> None:
    engine = GeminiCoachEngine()
    engine.settings = _test_settings(GEMINI_MAX_RETRIES=2)

    sleep_calls: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    monkeypatch.setattr(chain_module.asyncio, "sleep", fake_sleep)

    called_models: list[str] = []

    class FakeLLM:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            called_models.append(self.model_name)
            raise RuntimeError("403 PERMISSION_DENIED: API key not valid")
            yield  # pragma: no cover

    monkeypatch.setattr(engine, "_build_llm", lambda model_name=None, **_: FakeLLM(model_name))

    with pytest.raises(AIServiceUnavailableException) as exc_info:
        async for _ in engine.stream_coaching_response(
            user_message="Test",
            player_profile_text="Role: batter",
            performance_summary_text="None",
            retrieved_context="",
            chat_history=[],
        ):
            pass

    assert "authentication failed" in exc_info.value.message.lower()
    assert called_models == ["gemini-3.5-flash-lite"]
    assert sleep_calls == []


@pytest.mark.asyncio
async def test_structured_generation_retries_and_falls_back(monkeypatch) -> None:
    engine = GeminiCoachEngine()
    engine.settings = _test_settings(GEMINI_MAX_RETRIES=1)

    async def fake_sleep(_delay: float) -> None:
        return None

    monkeypatch.setattr(chain_module.asyncio, "sleep", fake_sleep)

    called_models: list[str] = []
    expected_plan = GeneratedTrainingPlanSchema(
        title="5-Day Swing Control Plan",
        ai_rationale="Focused on front-shoulder alignment.",
        drills=[
            GeneratedDrillItem(
                day_number=1,
                title="Cone Alignment Drill",
                category="batting",
                instructions="Drive straight past the bowler.",
                duration_mins=45,
            )
        ],
    )

    class FakeStructured:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def ainvoke(self, _messages):
            called_models.append(self.model_name)
            if self.model_name == "gemini-3.5-flash-lite":
                raise RuntimeError("503 UNAVAILABLE: experiencing high demand")
            return expected_plan

    class FakeLLM:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        def with_structured_output(self, _schema):
            return FakeStructured(self.model_name)

    monkeypatch.setattr(engine, "_build_llm", lambda model_name=None, **_: FakeLLM(model_name))

    result = await engine.generate_training_plan(
        focus_area="Swing batting",
        days_per_week=5,
        session_duration_mins=60,
        additional_context=None,
        player_profile_text="Role: batter",
        performance_summary_text="Runs: 45",
        retrieved_context="[Source 1] Batting Guide",
    )
    assert result.title == "5-Day Swing Control Plan"
    assert called_models == [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
    ]


@pytest.mark.asyncio
async def test_all_retries_and_fallback_fail_raises_friendly_error(monkeypatch) -> None:
    engine = GeminiCoachEngine()
    engine.settings = _test_settings(GEMINI_MAX_RETRIES=1)

    async def fake_sleep(_delay: float) -> None:
        return None

    monkeypatch.setattr(chain_module.asyncio, "sleep", fake_sleep)

    class FailingLLM:
        async def astream(self, _messages):
            raise RuntimeError("503 UNAVAILABLE: high demand")
            yield  # pragma: no cover

    monkeypatch.setattr(engine, "_build_llm", lambda **_: FailingLLM())

    with pytest.raises(AIServiceUnavailableException) as exc_info:
        async for _ in engine.stream_coaching_response(
            user_message="Help",
            player_profile_text="Role: batter",
            performance_summary_text="None",
            retrieved_context="",
            chat_history=[],
        ):
            pass

    assert "high demand" in exc_info.value.message.lower()


@pytest.mark.asyncio
async def test_chat_service_preserves_sse_streaming_and_citations_on_fallback(
    db_session, monkeypatch
) -> None:
    from app.models.user import User
    from app.schemas.chat import ChatPromptRequest, ChatSessionCreate
    from app.services import chat_service as chat_service_module

    user = User(
        email="sse_fallback@cricketclub.com",
        password_hash="hashed",
        full_name="SSE Tester",
        role="player",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    service = ChatService(db_session)
    service.engine.settings = _test_settings(GEMINI_MAX_RETRIES=1)

    async def fake_sleep(_delay: float) -> None:
        return None

    monkeypatch.setattr(chain_module.asyncio, "sleep", fake_sleep)

    citations = [
        {
            "document_id": "doc-1",
            "title": "Batting Fundamentals & Technical Correction Guide",
            "category": "batting",
            "skill_level": "all",
            "excerpt": "Point your front shoulder toward the bowler/mid-off.",
            "score": 0.89,
        }
    ]
    async def fake_retrieve(*_args, **_kwargs):
        return ("[Source 1] Batting Guide", citations)

    monkeypatch.setattr(
        chat_service_module,
        "retrieve_coaching_context",
        fake_retrieve,
    )

    class FakeLLM:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            if self.model_name == "gemini-3.5-flash-lite":
                raise RuntimeError("503 UNAVAILABLE: high demand")
            yield AIMessageChunk(content="Point your front shoulder toward mid-off.")

    monkeypatch.setattr(
        service.engine, "_build_llm", lambda model_name=None, **_: FakeLLM(model_name)
    )

    session = await service.create_session(
        user.id, ChatSessionCreate(title="Fallback SSE Test", topic_category="batting")
    )
    sse_chunks = []
    async for chunk in service.stream_message(
        user.id, session.id, ChatPromptRequest(message="How do I fix falling over?")
    ):
        sse_chunks.append(chunk)

    joined = "".join(sse_chunks)
    assert "event: sources" in joined
    assert "Batting Fundamentals & Technical Correction Guide" in joined
    assert "event: token" in joined
    assert "Point your front shoulder toward mid-off." in joined
    assert "event: done" in joined

    detail = await service.get_session_detail(user.id, session.id)
    assert len(detail.messages) == 2
    assert detail.messages[1].sender == "assistant"
    assert detail.messages[1].retrieved_sources == citations
    assert isinstance(SimpleNamespace(**{"ok": True}).ok, bool)


@pytest.mark.asyncio
async def test_mid_stream_503_emits_reset_and_recovers_via_fallback(
    db_session, monkeypatch
) -> None:
    from app.models.user import User
    from app.schemas.chat import ChatPromptRequest, ChatSessionCreate
    from app.services import chat_service as chat_service_module

    user = User(
        email="midstream_reset@cricketclub.com",
        password_hash="hashed",
        full_name="Midstream Tester",
        role="player",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    service = ChatService(db_session)
    service.engine.settings = _test_settings(GEMINI_MAX_RETRIES=0)

    citations = [
        {
            "document_id": "doc-2",
            "title": "Pace Bowling Biomechanics, Variations & Workload Management",
            "category": "pace_bowling",
            "skill_level": "all",
            "excerpt": "Angle the seam slightly toward first/second slip.",
            "score": 0.91,
        }
    ]
    async def fake_retrieve(*_args, **_kwargs):
        return ("[Source 1] Pace Guide", citations)

    monkeypatch.setattr(
        chat_service_module,
        "retrieve_coaching_context",
        fake_retrieve,
    )

    class FakeLLM:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            if self.model_name == "gemini-3.5-flash-lite":
                yield AIMessageChunk(content="Partial aborted ")
                raise RuntimeError("503 UNAVAILABLE: high demand")
            yield AIMessageChunk(content="Clean fallback outswinger advice.")

    monkeypatch.setattr(
        service.engine, "_build_llm", lambda model_name=None, **_: FakeLLM(model_name)
    )

    session = await service.create_session(
        user.id, ChatSessionCreate(title="Midstream Recovery", topic_category="pace_bowling")
    )
    sse_chunks = []
    async for chunk in service.stream_message(
        user.id, session.id, ChatPromptRequest(message="How do I bowl an outswinger?")
    ):
        sse_chunks.append(chunk)

    joined = "".join(sse_chunks)
    assert "event: sources" in joined
    assert "event: reset" in joined
    assert "event: done" in joined

    detail = await service.get_session_detail(user.id, session.id)
    assert len(detail.messages) == 2
    assert detail.messages[1].content == "Clean fallback outswinger advice."
    assert detail.messages[1].retrieved_sources == citations
