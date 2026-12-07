import hashlib
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.core.logging import get_logger
from app.rag.vector_store import get_vector_store

logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf"}


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def extract_text_from_bytes(file_name: str, raw_bytes: bytes) -> tuple[str, str]:
    """Extract plain text and infer source_type from uploaded/seed file bytes."""
    ext = Path(file_name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: .md, .txt, .pdf")

    if ext == ".pdf":
        import io

        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n\n".join(p.strip() for p in pages if p.strip())
        return text, "pdf"

    text = raw_bytes.decode("utf-8", errors="replace").strip()
    source_type = "markdown" if ext == ".md" else "txt"
    return text, source_type


def chunk_coaching_text(
    *,
    text: str,
    document_id: str,
    title: str,
    category: str,
    skill_level: str,
    file_name: str,
) -> list[Document]:
    """Split coaching document into overlapping semantic chunks with rich metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
    )
    raw_chunks = splitter.split_text(text)
    documents: list[Document] = []
    for idx, chunk in enumerate(raw_chunks):
        cleaned = chunk.strip()
        if not cleaned:
            continue
        documents.append(
            Document(
                page_content=cleaned,
                metadata={
                    "document_id": document_id,
                    "title": title,
                    "category": category,
                    "skill_level": skill_level,
                    "file_name": file_name,
                    "chunk_index": idx,
                },
            )
        )
    return documents


def index_document_chunks(chunks: list[Document], document_id: str) -> int:
    """Embed and upsert document chunks into ChromaDB."""
    if not chunks:
        return 0
    vector_store = get_vector_store()
    ids = [f"{document_id}_chunk_{c.metadata['chunk_index']}" for c in chunks]
    vector_store.add_documents(documents=chunks, ids=ids)
    logger.info(
        "Indexed document chunks into ChromaDB",
        extra={"extra_data": {"document_id": document_id, "chunks": len(chunks)}},
    )
    return len(chunks)
