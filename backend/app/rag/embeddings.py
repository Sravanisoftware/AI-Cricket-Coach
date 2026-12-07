import asyncio
from functools import lru_cache

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.config import get_settings
from app.core.exceptions import AIServiceUnavailableException
from app.core.logging import get_logger
from app.rag.errors import is_auth_or_key_error, is_retryable_gemini_error, sanitize_error_message

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_embedding_model() -> GoogleGenerativeAIEmbeddings:
    """Create and cache the Google Gemini embeddings client."""
    settings = get_settings()
    if not settings.is_gemini_configured:
        raise AIServiceUnavailableException(
            "GEMINI_API_KEY is missing. Configure GEMINI_API_KEY in backend/.env to generate embeddings."
        )
    logger.info(
        "Initializing Gemini embedding client",
        extra={
            "extra_data": {
                "model": settings.EMBEDDING_MODEL_NAME,
                "dimension": settings.EMBEDDING_DIMENSION,
            }
        },
    )
    return GoogleGenerativeAIEmbeddings(
        model=settings.EMBEDDING_MODEL_NAME,
        google_api_key=settings.GEMINI_API_KEY,
    )


async def _run_embedding_with_retry(operation_name: str, fn):
    settings = get_settings()
    max_attempts = max(1, 1 + settings.GEMINI_MAX_RETRIES)

    for attempt in range(max_attempts):
        try:
            return await asyncio.to_thread(fn)
        except AIServiceUnavailableException:
            raise
        except Exception as exc:
            safe_err = sanitize_error_message(exc, settings.GEMINI_API_KEY)
            if is_auth_or_key_error(exc):
                logger.error(
                    "Gemini embedding authentication failed (not retrying)",
                    extra={"extra_data": {"operation": operation_name}},
                )
                raise AIServiceUnavailableException(
                    "Gemini API authentication failed while generating embeddings. "
                    "Please check GEMINI_API_KEY configuration."
                ) from exc

            if is_retryable_gemini_error(exc) and (attempt + 1 < max_attempts):
                delay = min(
                    settings.GEMINI_RETRY_BASE_SECONDS * (2**attempt),
                    settings.GEMINI_RETRY_MAX_SECONDS,
                )
                logger.warning(
                    "Transient Gemini embedding error; retrying with backoff",
                    extra={
                        "extra_data": {
                            "operation": operation_name,
                            "attempt": attempt + 1,
                            "delay_seconds": delay,
                            "error": safe_err,
                        }
                    },
                )
                await asyncio.sleep(delay)
                continue

            logger.error(
                "Gemini embedding generation failed",
                extra={"extra_data": {"operation": operation_name, "error": safe_err}},
            )
            raise AIServiceUnavailableException(
                "Unable to generate coaching embeddings right now. Please try again shortly."
            ) from exc


async def embed_document_chunks(texts: list[str]) -> list[list[float]]:
    """Embed coaching document chunks using RETRIEVAL_DOCUMENT task type at 768 dims."""
    if not texts:
        return []
    settings = get_settings()
    model = get_embedding_model()

    def _call() -> list[list[float]]:
        try:
            return model.embed_documents(
                texts,
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=settings.EMBEDDING_DIMENSION,
            )
        except TypeError:
            # Compatibility fallback for minimal test doubles
            return model.embed_documents(texts)

    return await _run_embedding_with_retry("embed_document_chunks", _call)


async def embed_query_text(query: str) -> list[float]:
    """Embed a user search query using RETRIEVAL_QUERY task type at 768 dims."""
    settings = get_settings()
    model = get_embedding_model()

    def _call() -> list[float]:
        try:
            return model.embed_query(
                query,
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=settings.EMBEDDING_DIMENSION,
            )
        except TypeError:
            return model.embed_query(query)

    return await _run_embedding_with_retry("embed_query_text", _call)
