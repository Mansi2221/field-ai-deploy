from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def load_pdfs(directory: Path) -> list[dict[str, Any]]:
    """Load all PDFs from a directory using PyMuPDF."""
    import fitz

    documents = []
    pdf_files = sorted(directory.glob("**/*.pdf"))

    for pdf_path in pdf_files:
        try:
            doc = fitz.open(pdf_path)
            for page_num, page in enumerate(doc, 1):
                text = page.get_text().strip()
                if text:
                    documents.append({
                        "content": text,
                        "metadata": {
                            "source": str(pdf_path),
                            "page": page_num,
                            "total_pages": len(doc),
                        },
                    })
            doc.close()
        except Exception:
            logger.exception(f"Failed to load {pdf_path}")

    return documents


def load_csv(
    path: Path,
    text_columns: list[str],
    metadata_columns: list[str],
) -> list[dict[str, Any]]:
    """Load a CSV file, combining text columns into content."""
    documents = []

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            text_parts = [row[col] for col in text_columns if col in row and row[col]]
            if not text_parts:
                continue

            metadata = {col: row[col] for col in metadata_columns if col in row}
            metadata["source"] = str(path)

            documents.append({
                "content": "\n".join(text_parts),
                "metadata": metadata,
            })

    return documents
