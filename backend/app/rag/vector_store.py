from functools import lru_cache
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.embeddings import get_embedding_model

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_chroma_client() -> chromadb.ClientAPI:
    """Create and cache the ChromaDB client (persistent local or HTTP server)."""
    settings = get_settings()
    chroma_settings = ChromaSettings(anonymized_telemetry=False)

    if settings.CHROMA_MODE == "http":
        logger.info(
            "Connecting to ChromaDB HTTP server",
            extra={"extra_data": {"host": settings.CHROMA_HOST, "port": settings.CHROMA_PORT}},
        )
        return chromadb.HttpClient(
            host=settings.CHROMA_HOST,
            port=settings.CHROMA_PORT,
            settings=chroma_settings,
        )

    persist_dir = Path(settings.CHROMA_PERSIST_DIR).resolve()
    persist_dir.mkdir(parents=True, exist_ok=True)
    logger.info(
        "Initializing persistent local ChromaDB",
        extra={"extra_data": {"persist_dir": str(persist_dir)}},
    )
    return chromadb.PersistentClient(path=str(persist_dir), settings=chroma_settings)


def get_vector_store() -> Chroma:
    """Return the LangChain Chroma vector store bound to our coaching collection."""
    settings = get_settings()
    return Chroma(
        client=get_chroma_client(),
        collection_name=settings.CHROMA_COLLECTION_NAME,
        embedding_function=get_embedding_model(),
        collection_metadata={"hnsw:space": "cosine"},
    )


def delete_document_vectors(document_id: str) -> None:
    """Remove all vector chunks belonging to a specific knowledge document."""
    client = get_chroma_client()
    settings = get_settings()
    try:
        collection = client.get_collection(settings.CHROMA_COLLECTION_NAME)
        collection.delete(where={"document_id": document_id})
    except Exception as exc:
        logger.warning(
            "Could not delete vectors for document",
            extra={"extra_data": {"document_id": document_id, "error": str(exc)}},
        )


def check_vector_store_health() -> tuple[bool, int]:
    """Verify ChromaDB connectivity and return (is_healthy, chunk_count)."""
    try:
        client = get_chroma_client()
        settings = get_settings()
        collection = client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        return True, collection.count()
    except Exception as exc:
        logger.error("ChromaDB health check failed", extra={"extra_data": {"error": str(exc)}})
        return False, 0
