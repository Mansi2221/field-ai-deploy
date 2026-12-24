from __future__ import annotations

from typing import Any


def chunk_documents(
    documents: list[dict[str, Any]],
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[dict[str, Any]]:
    """Split documents into overlapping chunks for embedding."""
    chunks = []

    for doc in documents:
        text = doc["content"]
        metadata = doc.get("metadata", {})

        if len(text) <= chunk_size:
            chunks.append({"content": text, "metadata": {**metadata, "chunk_index": 0}})
            continue

        start = 0
        chunk_index = 0
        while start < len(text):
            end = start + chunk_size

            if end < len(text):
                # Try to break at a sentence boundary
                for sep in [". ", "\n\n", "\n", " "]:
                    last_sep = text[start:end].rfind(sep)
                    if last_sep > chunk_size // 2:
                        end = start + last_sep + len(sep)
                        break

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "content": chunk_text,
                    "metadata": {**metadata, "chunk_index": chunk_index},
                })
                chunk_index += 1

            start = end - chunk_overlap

    return chunks
