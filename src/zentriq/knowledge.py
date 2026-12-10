"""Product knowledge retrieval for the in-app assistant (offline embeddings)."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from .rag import embed_text

_DOC = Path(__file__).resolve().parent / "knowledge" / "zentriq.md"


def _split(text: str) -> list[dict]:
    sections: list[dict] = []
    title = "Overview"
    body: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if body:
                sections.append({"title": title, "text": "\n".join(body).strip()})
            title = line[3:].strip()
            body = []
        else:
            body.append(line)
    if body:
        sections.append({"title": title, "text": "\n".join(body).strip()})

    chunks: list[dict] = []
    for section in sections:
        text_value = section["text"]
        if len(text_value) <= 1100:
            chunks.append(section)
            continue
        paragraphs = [part.strip() for part in text_value.split("\n\n") if part.strip()]
        buffer = ""
        for paragraph in paragraphs:
            if len(buffer) + len(paragraph) > 900 and buffer:
                chunks.append({"title": section["title"], "text": buffer.strip()})
                buffer = ""
            buffer += paragraph + "\n\n"
        if buffer.strip():
            chunks.append({"title": section["title"], "text": buffer.strip()})
    return chunks


@lru_cache(maxsize=1)
def _index() -> list[dict]:
    text = _DOC.read_text(encoding="utf-8") if _DOC.exists() else ""
    chunks = _split(text)
    for chunk in chunks:
        chunk["vector"] = embed_text(f"{chunk['title']}\n{chunk['text']}")
    return chunks


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if not na or not nb:
        return 0.0
    return dot / (na * nb)


def search(query: str, limit: int = 6) -> list[dict]:
    query_vector = embed_text(query)
    scored = [
        (chunk, _cosine(query_vector, chunk["vector"]))
        for chunk in _index()
    ]
    scored.sort(key=lambda item: item[1], reverse=True)
    return [
        {"title": chunk["title"], "text": chunk["text"], "score": round(score, 3)}
        for chunk, score in scored[:limit]
        if score > 0
    ]
