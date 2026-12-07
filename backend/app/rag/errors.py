import asyncio
import re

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
