"""File service for extracting text from PDF and DOCX documents."""

import io
import os

import docx
from PyPDF2 import PdfReader


def extract_text_from_file(file_name: str, file_bytes: bytes) -> str:
    """Extract plain text from an uploaded file (PDF or DOCX)."""
    ext = file_name.split(".")[-1].lower()

    if ext == "pdf":
        # Use Azure Document Intelligence when AZURE_ADI_ENABLED=true and credentials are set
        if os.getenv("AZURE_ADI_ENABLED", "").lower() == "true":
            try:
                from services.adi_parser import extract_text, is_available

                if is_available():
                    return extract_text(file_bytes)
            except Exception as _adi_err:
                print(f"[file_service] ADI parse failed ({_adi_err}); falling back to PyPDF2")

        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join([p.extract_text() or "" for p in reader.pages])

    if ext == "docx":
        doc = docx.Document(io.BytesIO(file_bytes))
        return "\n".join([para.text for para in doc.paragraphs])

    if ext == "txt":
        return file_bytes.decode("utf-8")

    raise ValueError("Unsupported file type")
