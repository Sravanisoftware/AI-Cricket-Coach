import json
from collections.abc import AsyncGenerator
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AIServiceUnavailableException, NotFoundException
from app.core.logging import get_logger
from app.models.chat import ChatSession
from app.rag.chain import GeminiCoachEngine, sanitize_error_message
from app.rag.retriever import retrieve_coaching_context
from app.repositories.chat_repo import ChatRepository
from app.schemas.chat import ChatPromptRequest, ChatSessionCreate
from app.services.performance_service import PerformanceService
from app.services.profile_service import ProfileService

logger = get_logger(__name__)


def format_player_context(profile) -> str:
    return (
        f"Playing Role: {profile.playing_role}\n"
        f"Batting Style: {profile.batting_style}\n"
        f"Bowling Style: {profile.bowling_style}\n"
        f"Experience Level: {profile.experience_level}\n"
        f"Age Group: {profile.age_group}\n"
        f"Injury Notes: {profile.injury_notes or 'None reported'}\n"
        f"Primary Goals: {profile.primary_goals or 'General skill improvement'}"
    )


def format_performance_context(summary) -> str:
    return (
        f"Recent Sessions: {summary.total_sessions}\n"
        f"Runs / Balls (SR): {summary.total_runs} / {summary.total_balls_faced} "
        f"({summary.batting_strike_rate or 'N/A'})\n"
        f"Overs / Wickets (Econ): {summary.total_overs} / {summary.total_wickets} "
        f"({summary.bowling_economy or 'N/A'})\n"
        f"Average RPE: {summary.average_rpe or 'N/A'}\n"
        f"Common Dismissals: {', '.join(summary.common_dismissals) or 'None logged'}\n"
        f"Recent Reflections: {' | '.join(summary.recent_notes) or 'None logged'}"
    )


def _sse_event(event_type: str, data: dict) -> str:
    return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = ChatRepository(session)
        self.profile_service = ProfileService(session)
        self.performance_service = PerformanceService(session)
        self.engine = GeminiCoachEngine()

    async def create_session(self, user_id: UUID, payload: ChatSessionCreate) -> ChatSession:
        return await self.repo.create_session(
            user_id=user_id, title=payload.title, topic_category=payload.topic_category
        )

    async def list_sessions(self, user_id: UUID) -> list[ChatSession]:
        return await self.repo.list_sessions(user_id)

    async def get_session_detail(self, user_id: UUID, session_id: UUID) -> ChatSession:
        chat_session = await self.repo.get_session_with_messages(session_id, user_id)
        if chat_session is None:
            raise NotFoundException("Chat session not found.")
        return chat_session

    async def delete_session(self, user_id: UUID, session_id: UUID) -> None:
        chat_session = await self.get_session_detail(user_id, session_id)
        await self.repo.delete_session(chat_session)

    async def stream_message(
        self, user_id: UUID, session_id: UUID, payload: ChatPromptRequest
    ) -> AsyncGenerator[str, None]:
        """Run RAG retrieval + Gemini streaming and persist both turns in PostgreSQL."""
        chat_session = await self.get_session_detail(user_id, session_id)
        profile = await self.profile_service.get_or_create_default(user_id)
        summary = await self.performance_service.get_summary(user_id, limit=10)

        history = [
            {"sender": msg.sender, "content": msg.content}
            for msg in chat_session.messages[-8:]
        ]

        # Persist user message immediately
        await self.repo.add_message(
            session_id=chat_session.id,
            sender="user",
            content=payload.message,
        )

        # Auto-name default sessions from first prompt
        if chat_session.title == "Coaching Session" and len(chat_session.messages) <= 1:
            chat_session.title = payload.message[:65].strip()

        category = payload.topic_category or chat_session.topic_category
        profile_text = format_player_context(profile)
        perf_text = format_performance_context(summary)

        try:
            search_query = await self.engine.contextualize_query(payload.message, history)
            retrieved_context, citations = await retrieve_coaching_context(
                self.repo.session, search_query, category=category
            )

            yield _sse_event("sources", {"sources": citations})

            collected_chunks: list[str] = []
            async for event_kind, token in self.engine.stream_coaching_events(
                user_message=payload.message,
                player_profile_text=profile_text,
                performance_summary_text=perf_text,
                retrieved_context=retrieved_context,
                chat_history=history,
            ):
                if event_kind == "reset":
                    collected_chunks.clear()
                    yield _sse_event("reset", {})
                else:
                    collected_chunks.append(token)
                    yield _sse_event("token", {"token": token})

            full_answer = "".join(collected_chunks).strip()
            assistant_msg = await self.repo.add_message(
                session_id=chat_session.id,
                sender="assistant",
                content=full_answer,
                retrieved_sources=citations,
            )
            yield _sse_event(
                "done",
                {
                    "message_id": str(assistant_msg.id),
                    "sources": citations,
                },
            )
        except AIServiceUnavailableException as exc:
            yield _sse_event("error", {"code": exc.code, "message": exc.message})
        except Exception as exc:
            safe_err = sanitize_error_message(exc, get_settings().GEMINI_API_KEY)
            logger.error("Unexpected chat stream error", extra={"extra_data": {"error": safe_err}})
            yield _sse_event(
                "error",
                {
                    "code": "STREAM_ERROR",
                    "message": "The AI Coach encountered a temporary issue. Please try again in a moment.",
                },
            )
