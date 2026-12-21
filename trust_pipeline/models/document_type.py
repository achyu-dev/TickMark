"""Document Type Enumeration.

Purpose:
---------
Defines the supported document formats that can be
processed by VeritasAI.

Author:
VeritasAI
"""

from enum import StrEnum


class DocumentType(StrEnum):
    """Supported document types."""

    PDF = "pdf"
    DOCX = "docx"
