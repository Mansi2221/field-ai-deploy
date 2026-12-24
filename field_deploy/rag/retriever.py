from __future__ import annotations

import logging
from typing import Any

from field_deploy.config import FieldDeployConfig

logger = logging.getLogger(__name__)


class Retriever:
    """Vector similarity retrieval with optional reranking."""

    def __init__(self, config: FieldDeployConfig):
        self.config = config
        self._collection = None

    def index(self, chunks: list[dict[str, Any]]) -> int:
        """Index chunked documents into the vector store."""
        embeddings = self._embed([c["content"] for c in chunks])

        if self.config.ai.vector_store.provider == "qdrant":
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, PointStruct, VectorParams

            client = QdrantClient(
                url=self.config.ai.vector_store.url or ":memory:"
            )
            collection = self.config.ai.vector_store.collection

            client.recreate_collection(
                collection_name=collection,
                vectors_config=VectorParams(
                    size=self.config.ai.embedding.dimensions,
                    distance=Distance.COSINE,
                ),
            )

            points = [
                PointStruct(
                    id=i,
                    vector=emb,
                    payload={"content": c["content"], **c.get("metadata", {})},
                )
                for i, (c, emb) in enumerate(zip(chunks, embeddings))
            ]

            batch_size = 100
            for start in range(0, len(points), batch_size):
                client.upsert(
                    collection_name=collection,
                    points=points[start : start + batch_size],
                )

            self._collection = (client, collection)
            logger.info(f"Indexed {len(points)} vectors into {collection}")
            return len(points)

        raise ValueError(f"Unsupported vector store: {self.config.ai.vector_store.provider}")

    def retrieve(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        """Retrieve the most relevant chunks for a query."""
        top_k = top_k or self.config.retrieval.top_k
        query_embedding = self._embed([query])[0]

        if self._collection is None:
            raise RuntimeError("No indexed documents. Run index() first.")

        client, collection = self._collection
        results = client.search(
            collection_name=collection,
            query_vector=query_embedding,
            limit=top_k,
            score_threshold=self.config.retrieval.similarity_threshold,
        )

        chunks = []
        for hit in results:
            payload = hit.payload or {}
            content = payload.pop("content", "")
            chunks.append({
                "content": content,
                "metadata": payload,
                "score": hit.score,
            })

        if self.config.retrieval.rerank and len(chunks) > 1:
            chunks = self._rerank(query, chunks)

        return chunks

    def _embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a batch of texts."""
        if self.config.ai.embedding.provider == "openai":
            import openai
            client = openai.OpenAI()
            response = client.embeddings.create(
                model=self.config.ai.embedding.model,
                input=texts,
            )
            return [item.embedding for item in response.data]

        raise ValueError(f"Unsupported embedding provider: {self.config.ai.embedding.provider}")

    def _rerank(self, query: str, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Rerank retrieved chunks using a cross-encoder."""
        try:
            import cohere
            client = cohere.Client()
            response = client.rerank(
                query=query,
                documents=[c["content"] for c in chunks],
                top_n=len(chunks),
            )
            reranked = [chunks[r.index] for r in response.results]
            return reranked
        except Exception:
            logger.warning("Reranking failed, returning original order")
            return chunks
