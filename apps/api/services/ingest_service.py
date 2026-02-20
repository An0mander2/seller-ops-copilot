import logging
from pathlib import Path

from config import settings
from services.chunking import chunk_markdown
from services.chroma_store import get_chroma_client, get_collection
from services.embeddings import LocalEmbeddingsUnavailableError, get_embeddings_provider
from services.keyword_store import save_chunks as keyword_save_chunks, set_retrieval_mode

log = logging.getLogger(__name__)

OPENAI_QUOTA_ERRORS = ("RateLimitError", "insufficient_quota", "429", "quota")


class NoMarkdownFilesError(ValueError):
    """Raised when data/kb exists but contains no .md files."""


def _is_openai_quota_error(e: BaseException) -> bool:
    msg = str(e).lower()
    return type(e).__name__ == "RateLimitError" or any(k in msg for k in ("quota", "429", "insufficient_quota"))


def ingest_kb() -> tuple[int, bool]:
    """Read markdown from data/kb, chunk, embed (or keyword), store. Returns (chunks_ingested, fallback_used)."""
    kb_dir = settings.kb_dir
    log.info("ingest kb_dir=%s exists=%s", kb_dir, kb_dir.exists())
    if not kb_dir.is_dir():
        raise ValueError(
            f"Knowledge base directory not found: {kb_dir}. "
            "Set DATA_KB_DIR in .env or ensure repo has data/kb."
        )

    md_files = list(kb_dir.glob("*.md"))
    if not md_files:
        raise NoMarkdownFilesError(
            f"No markdown files (.md) found in {kb_dir}. "
            "Add one or more .md files to the knowledge base directory."
        )

    chunks: list[tuple[str, str, dict]] = []
    for path in md_files:
        doc_title = path.stem
        content = path.read_text(encoding="utf-8")
        for c in chunk_markdown(doc_title, content):
            chunks.append((c.chunk_id, c.text, {"doc_title": c.doc_title, "chunk_id": c.chunk_id}))

    if not chunks:
        raise NoMarkdownFilesError(
            f"No content chunks in markdown files under {kb_dir}. "
            "Ensure .md files contain parseable content."
        )

    ids = [c[0] for c in chunks]
    documents = [c[1] for c in chunks]
    metadatas = [c[2] for c in chunks]

    embedding_source: str = "openai"
    fallback_used = False

    # Keyword mode: store chunks in JSON, no embeddings
    if settings.embeddings_provider == "keyword":
        keyword_save_chunks([{"chunk_id": m["chunk_id"], "text": doc, "doc_title": m["doc_title"]} for doc, m in zip(documents, metadatas)])
        set_retrieval_mode("keyword")
        return len(chunks), False

    # Local mode (or openai with optional fallback)
    if settings.embeddings_provider == "local":
        try:
            provider = get_embeddings_provider("local")
            embedding_source = "local"
            embeddings = provider.embed(documents)
        except LocalEmbeddingsUnavailableError:
            log.warning("Local embeddings unavailable; falling back to keyword mode.")
            keyword_save_chunks([{"chunk_id": m["chunk_id"], "text": doc, "doc_title": m["doc_title"]} for doc, m in zip(documents, metadatas)])
            set_retrieval_mode("keyword")
            return len(chunks), True
    else:
        try:
            provider = get_embeddings_provider("openai")
            embeddings = provider.embed(documents)
        except Exception as e:
            if not _is_openai_quota_error(e):
                raise
            log.warning("OpenAI quota unavailable, trying local embeddings: %s", e)
            try:
                provider = get_embeddings_provider("local")
                embedding_source = "local"
                fallback_used = True
                embeddings = provider.embed(documents)
            except LocalEmbeddingsUnavailableError:
                log.warning("Local embeddings unavailable; falling back to keyword mode.")
                keyword_save_chunks([{"chunk_id": m["chunk_id"], "text": doc, "doc_title": m["doc_title"]} for doc, m in zip(documents, metadatas)])
                set_retrieval_mode("keyword")
                return len(chunks), True

    client = get_chroma_client()
    try:
        client.delete_collection(name=settings.chroma_collection_name)
    except Exception:
        pass
    coll = get_collection(metadata={
        "description": "KB chunks for seller-ops RAG",
        "embedding_source": embedding_source,
    })
    coll.add(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)
    set_retrieval_mode(embedding_source)
    return len(chunks), fallback_used


class IngestService:
    def run(self) -> tuple[int, bool]:
        return ingest_kb()


ingest_service = IngestService()
