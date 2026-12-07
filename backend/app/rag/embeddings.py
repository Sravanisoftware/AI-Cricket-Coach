from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_embedding_model() -> HuggingFaceEmbeddings:
    """Load and cache the Sentence Transformers embedding model once per process."""
    settings = get_settings()
    logger.info(
        "Loading SentenceTransformer embedding model",
        extra={"extra_data": {"model": settings.EMBEDDING_MODEL_NAME}},
    )
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL_NAME,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
