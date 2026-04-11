from __future__ import annotations

from graphrag_finance.config import get_settings
from graphrag_finance.utils.text import normalize_whitespace


def chunk_text(
    text: str,
    chunk_size: int | None = None,
    overlap_ratio: float | None = None,
) -> list[str]:
    settings = get_settings()
    chunk_size = chunk_size or settings.chunk_size
    overlap_ratio = overlap_ratio if overlap_ratio is not None else settings.chunk_overlap_ratio

    cleaned = normalize_whitespace(text)
    if not cleaned:
        return []

    tokens = cleaned.split(" ")
    if len(tokens) <= chunk_size:
        return [cleaned]

    overlap = max(1, int(chunk_size * overlap_ratio))
    step = max(1, chunk_size - overlap)

    chunks: list[str] = []
    for start in range(0, len(tokens), step):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        if not chunk_tokens:
            break
        chunks.append(" ".join(chunk_tokens))
        if end >= len(tokens):
            break
    return chunks
