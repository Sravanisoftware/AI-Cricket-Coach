from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and .env files."""

    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_ENV_FILE), ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "AI Cricket Coach"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "staging", "production", "test"] = "development"
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
        ]
    )

    # Security
    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-me-in-production-64-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://cricket_user:cricket_secure_password@localhost:5432/cricket_coach"
    )
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 300

    # Google Gemini API
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_FALLBACK_MODEL: str = "gemini-3.5-flash"
    GEMINI_TEMPERATURE: float = 0.4
    GEMINI_TIMEOUT_SECONDS: int = 60
    GEMINI_MAX_RETRIES: int = 2
    GEMINI_RETRY_BASE_SECONDS: float = 1.0
    GEMINI_RETRY_MAX_SECONDS: float = 4.0

    # Gemini Embeddings & pgvector RAG
    EMBEDDING_MODEL_NAME: str = "models/gemini-embedding-001"
    EMBEDDING_DIMENSION: int = 768
    RAG_TOP_K: int = 5
    RAG_SCORE_THRESHOLD: float = 0.60
    KNOWLEDGE_BASE_DIR: str = "./knowledge_base"
    MAX_UPLOAD_SIZE_MB: int = 10

    # Rate Limiting
    RATE_LIMIT_CHAT: str = "20/minute"
    RATE_LIMIT_AUTH: str = "15/minute"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> str:
        """
        Normalize cloud PostgreSQL URLs (e.g. Neon/Render) to asyncpg format
        and translate libpq SSL params (sslmode -> ssl) for asyncpg compatibility.
        """
        if not isinstance(value, str):
            return str(value)
        url = value.strip()
        if url.startswith("sqlite"):
            return url

        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://") :]
        elif url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://") :]

        parsed = urlparse(url)
        if not parsed.query:
            return url

        query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        normalized_pairs: list[tuple[str, str]] = []
        has_ssl = False
        for key, val in query_pairs:
            lower_key = key.lower()
            if lower_key == "channel_binding":
                continue
            if lower_key == "sslmode":
                has_ssl = True
                if val.lower() in ("require", "verify-ca", "verify-full"):
                    normalized_pairs.append(("ssl", "require"))
                elif val.lower() == "disable":
                    normalized_pairs.append(("ssl", "disable"))
                continue
            if lower_key == "ssl":
                has_ssl = True
            normalized_pairs.append((key, val))

        if not has_ssl and "neon.tech" in (parsed.hostname or ""):
            normalized_pairs.append(("ssl", "require"))

        return urlunparse(parsed._replace(query=urlencode(normalized_pairs)))

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                import json

                return json.loads(stripped)
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        if isinstance(value, list):
            return value
        return ["http://localhost:5173"]

    @property
    def knowledge_base_path(self) -> Path:
        return Path(self.KNOWLEDGE_BASE_DIR).resolve()

    @property
    def is_gemini_configured(self) -> bool:
        key = self.GEMINI_API_KEY.strip()
        return bool(key) and key != "your-google-gemini-api-key-here"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
