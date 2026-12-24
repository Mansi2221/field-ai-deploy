from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from field_deploy.config import DataSourceConfig, FieldDeployConfig
from field_deploy.ingest.chunker import chunk_documents
from field_deploy.ingest.loaders import load_csv, load_pdfs

logger = logging.getLogger(__name__)


class IngestPipeline:
    """Orchestrates data ingestion from multiple customer sources."""

    def __init__(self, config: FieldDeployConfig):
        self.config = config
        self._loaders = {
            "pdf_directory": self._load_pdf_source,
            "csv": self._load_csv_source,
            "postgres": self._load_postgres_source,
            "api": self._load_api_source,
        }

    def run(self) -> list[dict[str, Any]]:
        """Ingest all configured data sources and return chunked documents."""
        all_chunks = []

        for source in self.config.data_sources:
            loader = self._loaders.get(source.type)
            if not loader:
                logger.warning(f"Unknown source type: {source.type}, skipping")
                continue

            logger.info(f"Ingesting {source.type} source: {source.path or source.url}")
            documents = loader(source)
            chunks = chunk_documents(
                documents,
                chunk_size=source.chunk_size,
                chunk_overlap=source.chunk_overlap,
            )
            all_chunks.extend(chunks)
            logger.info(f"  → {len(documents)} docs → {len(chunks)} chunks")

        logger.info(f"Total: {len(all_chunks)} chunks from {len(self.config.data_sources)} sources")
        return all_chunks

    def _load_pdf_source(self, source: DataSourceConfig) -> list[dict[str, Any]]:
        return load_pdfs(Path(source.path))

    def _load_csv_source(self, source: DataSourceConfig) -> list[dict[str, Any]]:
        return load_csv(
            Path(source.path),
            text_columns=source.text_columns or [],
            metadata_columns=source.metadata_columns or [],
        )

    def _load_postgres_source(self, source: DataSourceConfig) -> list[dict[str, Any]]:
        import psycopg2

        conn = psycopg2.connect(source.connection)
        try:
            cur = conn.cursor()
            cur.execute(source.query)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
        finally:
            conn.close()

        return [
            {"content": str(row[1]), "metadata": dict(zip(columns, row))}
            for row in rows
        ]

    def _load_api_source(self, source: DataSourceConfig) -> list[dict[str, Any]]:
        import httpx

        headers = {}
        if source.auth and source.auth.startswith("bearer "):
            headers["Authorization"] = f"Bearer {source.auth.split(' ', 1)[1]}"

        response = httpx.get(source.url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, list):
            return [{"content": str(item), "metadata": {"source": source.url}} for item in data]
        return [{"content": str(data), "metadata": {"source": source.url}}]
