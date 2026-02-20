from dataclasses import dataclass

MAX_CHARS = 500
OVERLAP_CHARS = 80
STEP = MAX_CHARS - OVERLAP_CHARS  # 420


@dataclass
class Chunk:
    doc_title: str
    chunk_id: str
    text: str


def chunk_markdown(doc_title: str, content: str) -> list[Chunk]:
    """Split content into chunks of max ~500 chars with ~80 char overlap. chunk_id = doc_title + index."""
    if not content or not content.strip():
        return []
    text = content.strip()
    chunks: list[Chunk] = []
    start = 0
    idx = 0
    while start < len(text):
        end = min(start + MAX_CHARS, len(text))
        # Prefer breaking on sentence or newline near end
        slice_text = text[start:end]
        if end < len(text):
            for sep in ("\n\n", "\n", ". "):
                last = slice_text.rfind(sep)
                if last > MAX_CHARS // 2:
                    slice_text = slice_text[: last + len(sep)]
                    end = start + len(slice_text)
                    break
        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                Chunk(
                    doc_title=doc_title,
                    chunk_id=f"{doc_title}::{idx}",
                    text=chunk_text,
                )
            )
            idx += 1
        start += STEP
    return chunks
