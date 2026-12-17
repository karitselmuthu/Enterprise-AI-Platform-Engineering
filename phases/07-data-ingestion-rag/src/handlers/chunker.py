"""Overlapping character-window chunker preserving word boundaries."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChunkDraft:
    """Intermediate chunk produced before embedding and indexing."""

    chunk_index: int
    text: str
    char_start: int
    char_end: int


def chunk_text(
    text: str,
    chunk_size_chars: int = 320,
    chunk_overlap_chars: int = 64,
) -> list[ChunkDraft]:
    """Split normalized text into overlapping chunks cleanly without infinite loops."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size_chars:
        return [ChunkDraft(chunk_index=0, text=cleaned, char_start=0, char_end=len(cleaned))]

    chunks: list[ChunkDraft] = []
    start = 0
    idx = 0
    length = len(cleaned)

    while start < length:
        raw_end = min(start + chunk_size_chars, length)
        end = raw_end
        if raw_end < length:
            space_pos = cleaned.rfind(" ", start + max(1, chunk_size_chars // 2), raw_end)
            if space_pos > start:
                end = space_pos

        snippet = cleaned[start:end].strip()
        if snippet:
            chunks.append(ChunkDraft(chunk_index=idx, text=snippet, char_start=start, char_end=end))
            idx += 1

        if end >= length:
            break
        next_start = max(start + 1, end - chunk_overlap_chars)
        # Advance to next word boundary when inside a word so overlap snippets read cleanly.
        if next_start > start and cleaned[next_start - 1] != " ":
            next_space = cleaned.find(" ", next_start)
            if next_space != -1 and next_space + 1 < end:
                next_start = next_space + 1
        start = next_start

    return chunks
