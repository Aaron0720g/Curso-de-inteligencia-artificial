from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:

    index: int
    text: str


def split_into_chunks(text: str, size: int, overlap: int) -> list[TextChunk]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("Se requiere size >= 1 y 0 <= overlap < size.")

    words = re.findall(r"\S+", text)
    if not words:
        return []

    step = size - overlap
    chunks = []
    for start in range(0, len(words), step):
        part = words[start : start + size]
        if not part:
            break
        chunks.append(TextChunk(index=len(chunks), text=" ".join(part)))
        if start + size >= len(words):
            break
    return chunks
