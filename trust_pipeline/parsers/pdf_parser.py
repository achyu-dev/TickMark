"""PDF Parser.

Purpose:
---------
Parses PDF documents and converts them into a ParsedDocument.

Author:
VeritasAI
"""

from datetime import datetime
from pathlib import Path

import fitz

from trust_pipeline.models.document_type import DocumentType
from trust_pipeline.models.parser.document_metadata import DocumentMetadata
from trust_pipeline.models.parser.page import Page
from trust_pipeline.models.parser.parsed_document import ParsedDocument
from trust_pipeline.parsers.base_parser import BaseParser


class PDFParser(BaseParser):
    """Parser for PDF documents."""

    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse a PDF and return a ParsedDocument."""
        self._validate_file(file_path)

        document = self._open_document(file_path)

        try:
            metadata = self._extract_metadata(document)

            pages = self._extract_pages(document)

            return ParsedDocument(
                filename=file_path.name, document_type=DocumentType.PDF, metadata=metadata, pages=pages
            )

        finally:
            document.close()

    def _validate_file(self, file_path: Path) -> None:
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if file_path.suffix.lower() != ".pdf":
            raise ValueError("Input file must be a PDF.")

    def _open_document(self, file_path: Path) -> fitz.Document:
        return fitz.open(file_path)

    def _extract_metadata(self, document: fitz.Document) -> DocumentMetadata:
        metadata = document.metadata

        return DocumentMetadata(
            title=metadata.get("title"),
            author=metadata.get("author"),
            subject=metadata.get("subject"),
            keywords=metadata.get("keywords"),
            creator=metadata.get("creator"),
            producer=metadata.get("producer"),
            creation_date=self._parse_pdf_date(metadata.get("creationDate")),
            modification_date=self._parse_pdf_date(metadata.get("modDate")),
        )

    def _extract_pages(self, document: fitz.Document) -> list[Page]:
        pages = []

        for index in range(document.page_count):
            pdf_page = document.load_page(index)

            text = pdf_page.get_text("text")
            if not text.strip():
                # Image-only page (scanned PDF) — fall back to Tesseract OCR via PyMuPDF.
                # Requires: apt install tesseract-ocr tesseract-ocr-eng  (or brew install tesseract)
                tp = pdf_page.get_textpage_ocr(flags=3, language="eng", dpi=300, full=False)
                text = pdf_page.get_text("text", textpage=tp)

            page = Page(
                page_number=index + 1,
                text=text,
                width=pdf_page.rect.width,
                height=pdf_page.rect.height,
            )

            pages.append(page)

        return pages

    def _parse_pdf_date(self, pdf_date: str | None) -> datetime | None:
        if not pdf_date:
            return None

        try:
            pdf_date = pdf_date.replace("D:", "")

            return datetime.strptime(pdf_date[:14], "%Y%m%d%H%M%S")

        except Exception:
            return None
