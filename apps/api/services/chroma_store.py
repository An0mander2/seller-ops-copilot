import os
from pathlib import Path

from config import settings


def ensure_chroma_dir() -> Path:
    """Ensure apps/api/.chroma exists and is writable. Raises OSError if not."""
    path = settings.chroma_path
    path.mkdir(parents=True, exist_ok=True)
    if not os.access(path, os.W_OK):
        raise OSError(f"Chroma path is not writable: {path}")
    return path


def get_chroma_client():
    import chromadb
    from chromadb.config import Settings as ChromaSettings

    path = ensure_chroma_dir()
    return chromadb.PersistentClient(
        path=str(path),
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_collection(metadata: dict | None = None):
    client = get_chroma_client()
    meta = metadata if metadata is not None else {"description": "KB chunks for seller-ops RAG"}
    return client.get_or_create_collection(
        name=settings.chroma_collection_name,
        metadata=meta,
    )


def get_collection_embedding_source() -> str:
    """Return the embedding source used for the current collection (openai or local)."""
    coll = get_collection()
    return coll.metadata.get("embedding_source") or "openai"


def add_chunks(ids: list[str], documents: list[str], metadatas: list[dict]):
    coll = get_collection()
    coll.add(ids=ids, documents=documents, metadatas=metadatas)


def query_chunks(query_embedding: list[float], n_results: int = 4):
    coll = get_collection()
    res = coll.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    return res


def get_chroma_count() -> int:
    """Return number of documents in the collection, or 0 on error (for kb_ready check)."""
    try:
        coll = get_collection()
        return coll.count()
    except Exception:
        return 0
