"""adi_parser.py — Azure Document Intelligence PDF parser (optional backend).

Activated when AZURE_ADI_ENABLED=true in .env.
Falls back to PyPDF2 in file_service.py when the env flag is absent or credentials
are missing.

Required env vars (when enabled):
  AZURE_DOC_INTEL_KEY       — Azure Document Intelligence API key
  AZURE_DOC_INTEL_ENDPOINT  — Azure Document Intelligence endpoint URL
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv(override=True)

_KEY = os.getenv("AZURE_DOC_INTEL_KEY")
_ENDPOINT = os.getenv("AZURE_DOC_INTEL_ENDPOINT")


def is_available() -> bool:
    """Return True when ADI credentials are configured."""
    return bool(_KEY and _ENDPOINT)


def extract_text(file_bytes: bytes) -> str:
    """Parse a PDF with Azure Document Intelligence (prebuilt-layout model).

    Returns the full document text as a plain string.
    Raises RuntimeError when credentials are missing or the ADI call fails.
    """
    if not is_available():
        raise RuntimeError(
            "Azure Document Intelligence credentials not set. "
            "Provide AZURE_DOC_INTEL_KEY and AZURE_DOC_INTEL_ENDPOINT in .env."
        )

    try:
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
        from azure.core.credentials import AzureKeyCredential
    except ImportError as exc:
        raise RuntimeError(
            "azure-ai-documentintelligence is not installed. Run: pip install azure-ai-documentintelligence"
        ) from exc

    client = DocumentIntelligenceClient(
        endpoint=_ENDPOINT,
        credential=AzureKeyCredential(_KEY),
        api_version="2024-11-30",
    )

    poller = client.begin_analyze_document("prebuilt-layout", AnalyzeDocumentRequest(bytes_source=file_bytes))
    result = poller.result()

    # result.content is the full document text extracted by ADI
    return result.content or ""


def extract_structured(file_bytes: bytes) -> dict:
    """Parse a PDF and return a structured dict with pages, lines, and tables.

    Keys: ``content`` (full text), ``pages`` (list of page dicts with lines and
    selection marks), ``tables`` (list of table dicts with row/column cells).
    """
    if not is_available():
        raise RuntimeError("Azure Document Intelligence credentials not set.")

    try:
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
        from azure.core.credentials import AzureKeyCredential
    except ImportError as exc:
        raise RuntimeError("azure-ai-documentintelligence is not installed.") from exc

    client = DocumentIntelligenceClient(
        endpoint=_ENDPOINT,
        credential=AzureKeyCredential(_KEY),
        api_version="2024-11-30",
    )

    poller = client.begin_analyze_document("prebuilt-layout", AnalyzeDocumentRequest(bytes_source=file_bytes))
    result = poller.result()

    pages = []
    for page in result.pages or []:
        lines = []
        if page.lines:
            for line in page.lines:
                words = _get_words(page, line)
                lines.append(
                    {
                        "content": line.content,
                        "polygon": line.polygon,
                        "words": [{"content": w.content, "confidence": w.confidence} for w in words],
                    }
                )
        pages.append(
            {
                "page_number": page.page_number,
                "width": page.width,
                "height": page.height,
                "unit": page.unit,
                "lines": lines,
            }
        )

    tables = []
    for table in result.tables or []:
        cells = [
            {
                "row": cell.row_index,
                "col": cell.column_index,
                "content": cell.content,
            }
            for cell in table.cells
        ]
        tables.append(
            {
                "row_count": table.row_count,
                "col_count": table.column_count,
                "cells": cells,
            }
        )

    return {
        "content": result.content or "",
        "pages": pages,
        "tables": tables,
    }


def _get_words(page: object, line: object) -> list:
    """Return the words from a page that fall within a line's spans."""
    result = []
    for word in page.words:
        if _in_span(word, line.spans):
            result.append(word)
    return result


def _in_span(word: object, spans: object) -> bool:
    for span in spans:
        if word.span.offset >= span.offset and (word.span.offset + word.span.length) <= (span.offset + span.length):
            return True
    return False
