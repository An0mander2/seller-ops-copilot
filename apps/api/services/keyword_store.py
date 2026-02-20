"""Keyword-mode storage and retrieval when embeddings are unavailable."""
import json
import re
from pathlib import Path

from config import settings

STORE_DIR = Path(__file__).resolve().parent.parent / ".store"
CHUNKS_FILE = STORE_DIR / "kb_chunks.json"
MODE_FILE = STORE_DIR / "retrieval_mode.txt"


def _ensure_store():
    STORE_DIR.mkdir(parents=True, exist_ok=True)


def set_retrieval_mode(mode: str) -> None:
    """Set current retrieval mode to openai, local, or keyword."""
    _ensure_store()
    MODE_FILE.write_text(mode.strip().lower(), encoding="utf-8")


def get_retrieval_mode() -> str:
    """Return current retrieval mode from .store or Chroma default (openai)."""
    if MODE_FILE.exists():
        return MODE_FILE.read_text(encoding="utf-8").strip().lower() or "openai"
    return "openai"


def save_chunks(chunks: list[dict]) -> None:
    """Save chunks to .store/kb_chunks.json. Each chunk: {chunk_id, text, doc_title}."""
    _ensure_store()
    out = [
        {"chunk_id": c.get("chunk_id", ""), "text": c.get("text", ""), "doc_title": c.get("doc_title", "")}
        for c in chunks
    ]
    CHUNKS_FILE.write_text(json.dumps(out, indent=2), encoding="utf-8")
    set_retrieval_mode("keyword")


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def query_by_keywords(query: str, n_results: int = 4) -> list[dict]:
    """Return top n_results chunks by keyword overlap. Each dict: doc_title, chunk_id, document (snippet)."""
    if not CHUNKS_FILE.exists():
        return []
    raw = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    chunks = [c for c in raw if isinstance(c, dict) and (c.get("text") or c.get("document"))]
    if not chunks:
        return []
    q_tokens = _tokenize(query)
    scored = []
    for c in chunks:
        text = c.get("text") or c.get("document") or ""
        t_tokens = _tokenize(text)
        overlap = len(q_tokens & t_tokens) / (len(q_tokens) + 1e-6)
        scored.append((overlap, {"doc_title": c.get("doc_title", ""), "chunk_id": c.get("chunk_id", ""), "document": text}))
    scored.sort(key=lambda x: -x[0])
    return [s[1] for s in scored[:n_results]]


def keyword_retrieve_with_scores(query: str, n_results: int = 4) -> tuple[list[dict], list[float]]:
    """Return (retrieved chunks, fake distances for compatibility). Lower distance = better match."""
    rows = query_by_keywords(query, n_results)
    # Return distances as 1 - normalized_score so lower = better (compatible with vector distance)
    scores = [1.0 - min(1.0, len(_tokenize(query) & _tokenize(r.get("document", ""))) / 10) for r in rows]
    return rows, scores


def has_kb_chunks() -> bool:
    """True if keyword store has at least one chunk (for kb_ready check)."""
    if not CHUNKS_FILE.exists():
        return False
    try:
        raw = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
        chunks = [c for c in raw if isinstance(c, dict) and (c.get("text") or c.get("document"))]
        return len(chunks) > 0
    except (json.JSONDecodeError, OSError):
        return False
