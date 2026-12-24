from __future__ import annotations

import logging
from typing import Any, AsyncIterator

from field_deploy.config import FieldDeployConfig
from field_deploy.rag.retriever import Retriever

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a helpful assistant for {customer_name}.
Answer questions based ONLY on the provided context. If the context doesn't
contain enough information to answer, say so clearly — do not make up information.

Context:
{context}"""


class RAGEngine:
    """Core RAG engine: retrieve relevant chunks, generate grounded answers."""

    def __init__(self, config: FieldDeployConfig):
        self.config = config
        self.retriever = Retriever(config)
        self._client = None

    @property
    def client(self):
        if self._client is None:
            if self.config.ai.llm.provider == "anthropic":
                import anthropic
                self._client = anthropic.Anthropic()
            else:
                import openai
                self._client = openai.OpenAI()
        return self._client

    def query(self, question: str, conversation_history: list[dict] | None = None) -> dict[str, Any]:
        """Synchronous RAG query: retrieve → generate → return with sources."""
        chunks = self.retriever.retrieve(question)
        context = self._format_context(chunks)

        system = SYSTEM_PROMPT.format(
            customer_name=self.config.customer.name,
            context=context,
        )

        messages = []
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": question})

        if self.config.ai.llm.provider == "anthropic":
            response = self.client.messages.create(
                model=self.config.ai.llm.model,
                max_tokens=self.config.ai.llm.max_tokens,
                temperature=self.config.ai.llm.temperature,
                system=system,
                messages=messages,
            )
            answer = response.content[0].text
            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
        else:
            response = self.client.chat.completions.create(
                model=self.config.ai.llm.model,
                max_tokens=self.config.ai.llm.max_tokens,
                temperature=self.config.ai.llm.temperature,
                messages=[{"role": "system", "content": system}, *messages],
            )
            answer = response.choices[0].message.content
            usage = {
                "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens,
            }

        return {
            "answer": answer,
            "sources": [
                {
                    "content": c["content"][:200],
                    "metadata": c["metadata"],
                    "score": c.get("score", 0),
                }
                for c in chunks
            ],
            "usage": usage,
        }

    async def stream(self, question: str, conversation_history: list[dict] | None = None) -> AsyncIterator[str]:
        """Streaming RAG query for real-time chat UI."""
        chunks = self.retriever.retrieve(question)
        context = self._format_context(chunks)

        system = SYSTEM_PROMPT.format(
            customer_name=self.config.customer.name,
            context=context,
        )

        messages = []
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": question})

        if self.config.ai.llm.provider == "anthropic":
            import anthropic
            async_client = anthropic.AsyncAnthropic()
            async with async_client.messages.stream(
                model=self.config.ai.llm.model,
                max_tokens=self.config.ai.llm.max_tokens,
                temperature=self.config.ai.llm.temperature,
                system=system,
                messages=messages,
            ) as stream:
                async for text in stream.text_stream:
                    yield text

    def _format_context(self, chunks: list[dict[str, Any]]) -> str:
        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("metadata", {}).get("source", "unknown")
            parts.append(f"[{i}] (Source: {source})\n{chunk['content']}")
        return "\n\n---\n\n".join(parts)
