import asyncio
import re
from collections.abc import AsyncGenerator, Awaitable, Callable
from typing import Any, TypeVar

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.exceptions import AIServiceUnavailableException
from app.core.logging import get_logger
from app.rag.prompts import (
    COACHING_SYSTEM_PROMPT,
    QUIZ_SYSTEM_PROMPT,
    TRAINING_PLAN_SYSTEM_PROMPT,
)

logger = get_logger(__name__)
T = TypeVar("T")

_AUTH_MARKERS = (
    "401",
    "403",
    "unauthenticated",
    "permission_denied",
    "api_key_invalid",
    "api key not valid",
    "invalid api key",
    "expired api key",
    "api key expired",
)

_RETRYABLE_MARKERS = (
    "503",
    "unavailable",
    "high demand",
    "overloaded",
    "try again later",
    "429",
    "resource_exhausted",
    "rate limit",
    "too many requests",
    "500",
    "502",
    "504",
    "timed out",
    "timeout",
    "temporarily unavailable",
)


def sanitize_error_message(exc: Exception, api_key: str = "") -> str:
    """Redact any API key or credential tokens before logging or returning errors."""
    msg = str(exc)
    if api_key and api_key.strip():
        msg = msg.replace(api_key.strip(), "[REDACTED]")
    msg = re.sub(r"(?i)(api[_-]?key|key|token)\s*[:=]\s*['\"]?[^\s'\"&,}]+", r"\1=[REDACTED]", msg)
    msg = re.sub(r"\b(?:AIza|AQ\.)[A-Za-z0-9_.-]{10,}\b", "[REDACTED]", msg)
    msg = re.sub(r"(?i)Bearer\s+[A-Za-z0-9_.-]+", "Bearer [REDACTED]", msg)
    return msg[:500]


def is_auth_or_key_error(exc: Exception) -> bool:
    """Return True for non-retryable authentication / invalid API key errors."""
    text = str(exc).lower()
    return any(marker in text for marker in _AUTH_MARKERS)


def is_retryable_gemini_error(exc: Exception) -> bool:
    """Return True for transient Gemini errors (503 high demand, 429 rate limit, timeouts)."""
    if is_auth_or_key_error(exc):
        return False
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, ConnectionError)):
        return True
    text = str(exc).lower()
    return any(marker in text for marker in _RETRYABLE_MARKERS)


def _extract_text_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict) and part.get("text")
        ]
        return "".join(parts)
    return str(content or "")


class GeneratedDrillItem(BaseModel):
    day_number: int = Field(ge=1, le=7)
    title: str
    category: str
    instructions: str
    duration_mins: int = Field(ge=10, le=180)


class GeneratedTrainingPlanSchema(BaseModel):
    title: str
    ai_rationale: str
    drills: list[GeneratedDrillItem]


class GeneratedQuizQuestion(BaseModel):
    id: int
    question: str
    options: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)
    explanation: str
    source_title: str | None = None


class GeneratedQuizSchema(BaseModel):
    title: str
    questions: list[GeneratedQuizQuestion]


class GeminiCoachEngine:
    """Wrapper around LangChain ChatGoogleGenerativeAI with retry and verified fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _candidate_models(self) -> list[str]:
        models = [self.settings.GEMINI_MODEL.strip()]
        fallback = self.settings.GEMINI_FALLBACK_MODEL.strip()
        if fallback and fallback not in models:
            models.append(fallback)
        return models

    def _backoff_seconds(self, attempt_idx: int) -> float:
        delay = self.settings.GEMINI_RETRY_BASE_SECONDS * (2**attempt_idx)
        return min(delay, self.settings.GEMINI_RETRY_MAX_SECONDS)

    def _build_llm(
        self,
        *,
        model_name: str | None = None,
        temperature: float | None = None,
        streaming: bool = False,
    ) -> ChatGoogleGenerativeAI:
        if not self.settings.is_gemini_configured:
            raise AIServiceUnavailableException(
                "GEMINI_API_KEY is missing. Configure GEMINI_API_KEY in backend/.env to enable AI coaching."
            )
        return ChatGoogleGenerativeAI(
            model=model_name or self.settings.GEMINI_MODEL,
            google_api_key=self.settings.GEMINI_API_KEY,
            temperature=self.settings.GEMINI_TEMPERATURE if temperature is None else temperature,
            timeout=self.settings.GEMINI_TIMEOUT_SECONDS,
            max_retries=0,
            streaming=streaming,
        )

    async def _run_with_retry_and_fallback(
        self,
        *,
        operation_name: str,
        temperature: float | None,
        runner: Callable[[ChatGoogleGenerativeAI], Awaitable[T]],
        friendly_failure_message: str,
    ) -> T:
        models = self._candidate_models()
        max_attempts = max(1, 1 + self.settings.GEMINI_MAX_RETRIES)

        for model_idx, model_name in enumerate(models):
            llm = self._build_llm(model_name=model_name, temperature=temperature, streaming=False)
            for attempt in range(max_attempts):
                try:
                    return await runner(llm)
                except AIServiceUnavailableException:
                    raise
                except Exception as exc:
                    safe_err = sanitize_error_message(exc, self.settings.GEMINI_API_KEY)
                    if is_auth_or_key_error(exc):
                        logger.error(
                            "Gemini authentication failed (not retrying)",
                            extra={"extra_data": {"operation": operation_name, "model": model_name}},
                        )
                        raise AIServiceUnavailableException(
                            "Gemini API authentication failed. Please check GEMINI_API_KEY configuration."
                        ) from exc

                    retryable = is_retryable_gemini_error(exc)
                    has_more_retries = retryable and (attempt + 1 < max_attempts)
                    if has_more_retries:
                        delay = self._backoff_seconds(attempt)
                        logger.warning(
                            "Transient Gemini error; retrying with backoff",
                            extra={
                                "extra_data": {
                                    "operation": operation_name,
                                    "model": model_name,
                                    "attempt": attempt + 1,
                                    "delay_seconds": delay,
                                    "error": safe_err,
                                }
                            },
                        )
                        await asyncio.sleep(delay)
                        continue

                    has_fallback = model_idx + 1 < len(models)
                    if has_fallback:
                        logger.warning(
                            "Primary Gemini model failed; switching to fallback model",
                            extra={
                                "extra_data": {
                                    "operation": operation_name,
                                    "failed_model": model_name,
                                    "fallback_model": models[model_idx + 1],
                                    "error": safe_err,
                                }
                            },
                        )
                        break

                    logger.error(
                        "Gemini operation failed after retries and fallback",
                        extra={
                            "extra_data": {
                                "operation": operation_name,
                                "model": model_name,
                                "error": safe_err,
                            }
                        },
                    )
                    raise AIServiceUnavailableException(friendly_failure_message) from exc

        raise AIServiceUnavailableException(friendly_failure_message)

    async def contextualize_query(
        self, query: str, recent_history: list[dict[str, str]]
    ) -> str:
        """Rewrite follow-up questions into standalone retrieval queries when history exists."""
        if not recent_history:
            return query

        history_text = "\n".join(
            f"{m['sender'].upper()}: {m['content'][:400]}" for m in recent_history[-4:]
        )
        prompt = [
            SystemMessage(
                content=(
                    "Rewrite the player's latest question into a concise standalone cricket coaching search query "
                    "using the conversation context. Output ONLY the rewritten search query."
                )
            ),
            HumanMessage(
                content=f"Conversation:\n{history_text}\n\nLatest Question: {query}"
            ),
        ]
        try:
            response = await self._run_with_retry_and_fallback(
                operation_name="contextualize_query",
                temperature=0.0,
                runner=lambda llm: llm.ainvoke(prompt),
                friendly_failure_message="Unable to contextualize query.",
            )
            rewritten = _extract_text_content(response.content).strip()
            return rewritten or query
        except AIServiceUnavailableException as exc:
            if "authentication failed" in exc.message.lower() or "missing" in exc.message.lower():
                raise
            logger.warning(
                "Query contextualization fell back to original query",
                extra={"extra_data": {"reason": exc.message}},
            )
            return query

    def _build_chat_messages(
        self,
        *,
        user_message: str,
        player_profile_text: str,
        performance_summary_text: str,
        retrieved_context: str,
        chat_history: list[dict[str, str]],
    ) -> list[BaseMessage]:
        context_block = (
            f"<player_profile>\n{player_profile_text}\n</player_profile>\n\n"
            f"<performance_summary>\n{performance_summary_text}\n</performance_summary>\n\n"
            f"<retrieved_knowledge>\n"
            f"{retrieved_context if retrieved_context else 'No high-confidence knowledge base passages matched this exact query.'}\n"
            f"</retrieved_knowledge>"
        )

        messages: list[BaseMessage] = [
            SystemMessage(content=f"{COACHING_SYSTEM_PROMPT}\n\n{context_block}")
        ]
        for msg in chat_history[-8:]:
            if msg["sender"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))
        messages.append(HumanMessage(content=user_message))
        return messages

    async def stream_coaching_events(
        self,
        *,
        user_message: str,
        player_profile_text: str,
        performance_summary_text: str,
        retrieved_context: str,
        chat_history: list[dict[str, str]],
    ) -> AsyncGenerator[tuple[str, str], None]:
        """
        Stream ('token', text) and ('reset', '') events with exponential-backoff retry
        and verified fallback model support (including mid-stream 503/429 recovery).
        """
        messages = self._build_chat_messages(
            user_message=user_message,
            player_profile_text=player_profile_text,
            performance_summary_text=performance_summary_text,
            retrieved_context=retrieved_context,
            chat_history=chat_history,
        )
        models = self._candidate_models()
        max_attempts = max(1, 1 + self.settings.GEMINI_MAX_RETRIES)
        friendly_msg = (
            "The AI Coach is temporarily experiencing high demand. "
            "Please wait a moment and try sending your message again."
        )
        needs_reset = False

        for model_idx, model_name in enumerate(models):
            llm = self._build_llm(model_name=model_name, streaming=True)
            for attempt in range(max_attempts):
                emitted_any_token = False
                if needs_reset:
                    yield ("reset", "")
                    needs_reset = False
                try:
                    async for chunk in llm.astream(messages):
                        text = _extract_text_content(chunk.content)
                        if text:
                            emitted_any_token = True
                            yield ("token", text)
                    return
                except AIServiceUnavailableException:
                    raise
                except Exception as exc:
                    safe_err = sanitize_error_message(exc, self.settings.GEMINI_API_KEY)
                    if is_auth_or_key_error(exc):
                        logger.error(
                            "Gemini authentication failed during streaming (not retrying)",
                            extra={"extra_data": {"model": model_name}},
                        )
                        raise AIServiceUnavailableException(
                            "Gemini API authentication failed. Please check GEMINI_API_KEY configuration."
                        ) from exc

                    retryable = is_retryable_gemini_error(exc)
                    if retryable and (attempt + 1 < max_attempts):
                        delay = self._backoff_seconds(attempt)
                        logger.warning(
                            "Transient Gemini streaming error; retrying with backoff",
                            extra={
                                "extra_data": {
                                    "model": model_name,
                                    "attempt": attempt + 1,
                                    "delay_seconds": delay,
                                    "mid_stream": emitted_any_token,
                                    "error": safe_err,
                                }
                            },
                        )
                        if emitted_any_token:
                            needs_reset = True
                        await asyncio.sleep(delay)
                        continue

                    if model_idx + 1 < len(models):
                        logger.warning(
                            "Primary Gemini streaming model unavailable; falling back",
                            extra={
                                "extra_data": {
                                    "failed_model": model_name,
                                    "fallback_model": models[model_idx + 1],
                                    "mid_stream": emitted_any_token,
                                    "error": safe_err,
                                }
                            },
                        )
                        if emitted_any_token:
                            needs_reset = True
                        break

                    logger.error(
                        "Gemini streaming failed across all retries and fallback models",
                        extra={"extra_data": {"model": model_name, "error": safe_err}},
                    )
                    raise AIServiceUnavailableException(friendly_msg) from exc

        raise AIServiceUnavailableException(friendly_msg)

    async def stream_coaching_response(
        self,
        *,
        user_message: str,
        player_profile_text: str,
        performance_summary_text: str,
        retrieved_context: str,
        chat_history: list[dict[str, str]],
    ) -> AsyncGenerator[str, None]:
        """Stream coaching text tokens with retry and fallback support."""
        async for event_kind, payload in self.stream_coaching_events(
            user_message=user_message,
            player_profile_text=player_profile_text,
            performance_summary_text=performance_summary_text,
            retrieved_context=retrieved_context,
            chat_history=chat_history,
        ):
            if event_kind == "token":
                yield payload

    async def generate_training_plan(
        self,
        *,
        focus_area: str,
        days_per_week: int,
        session_duration_mins: int,
        additional_context: str | None,
        player_profile_text: str,
        performance_summary_text: str,
        retrieved_context: str,
    ) -> GeneratedTrainingPlanSchema:
        """Generate a structured weekly training plan grounded in RAG context."""
        user_prompt = (
            f"<player_profile>\n{player_profile_text}\n</player_profile>\n\n"
            f"<performance_summary>\n{performance_summary_text}\n</performance_summary>\n\n"
            f"<retrieved_knowledge>\n{retrieved_context or 'Use core cricket coaching principles.'}\n</retrieved_knowledge>\n\n"
            f"Create a {days_per_week}-day weekly training plan focused on '{focus_area}', "
            f"with each day's total drill duration near {session_duration_mins} minutes.\n"
            f"Additional player notes: {additional_context or 'None'}.\n"
            f"Return at least {days_per_week} drills spread across day_number 1..{days_per_week}."
        )
        prompt_messages = [
            SystemMessage(content=TRAINING_PLAN_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

        async def _run(llm: ChatGoogleGenerativeAI) -> GeneratedTrainingPlanSchema:
            structured_llm = llm.with_structured_output(GeneratedTrainingPlanSchema)
            result = await structured_llm.ainvoke(prompt_messages)
            if not isinstance(result, GeneratedTrainingPlanSchema):
                raise ValueError("Unexpected structured output type for training plan.")
            return result

        return await self._run_with_retry_and_fallback(
            operation_name="generate_training_plan",
            temperature=0.35,
            runner=_run,
            friendly_failure_message=(
                "The AI Coach is temporarily busy and could not generate your training plan. "
                "Please try again in a moment."
            ),
        )

    async def generate_quiz(
        self,
        *,
        category: str,
        difficulty: str,
        num_questions: int,
        retrieved_context: str,
    ) -> GeneratedQuizSchema:
        """Generate a RAG-grounded multiple-choice cricket quiz via Gemini."""
        user_prompt = (
            f"<retrieved_knowledge>\n{retrieved_context or 'Use standard MCC laws and cricket coaching principles.'}\n</retrieved_knowledge>\n\n"
            f"Generate a {num_questions}-question cricket coaching quiz.\n"
            f"Category: {category}\n"
            f"Difficulty: {difficulty}\n"
            f"Number questions sequentially starting at id=1. Ensure 4 distinct options per question."
        )
        prompt_messages = [
            SystemMessage(content=QUIZ_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

        async def _run(llm: ChatGoogleGenerativeAI) -> GeneratedQuizSchema:
            structured_llm = llm.with_structured_output(GeneratedQuizSchema)
            result: Any = await structured_llm.ainvoke(prompt_messages)
            if not isinstance(result, GeneratedQuizSchema):
                raise ValueError("Unexpected structured output type for quiz.")
            return result

        return await self._run_with_retry_and_fallback(
            operation_name="generate_quiz",
            temperature=0.3,
            runner=_run,
            friendly_failure_message=(
                "The AI Coach is temporarily busy and could not generate a quiz right now. "
                "Please try again in a moment."
            ),
        )
