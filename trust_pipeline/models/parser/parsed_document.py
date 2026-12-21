"""Parsed Document Model.

Purpose:
---------
Represents an entire parsed document produced by the
document parser.

Author:
VeritasAI
"""

from pydantic import Field, computed_field

from trust_pipeline.models.base_model import VeritasBaseModel
from trust_pipeline.models.document_type import DocumentType
from trust_pipeline.models.parser.document_metadata import DocumentMetadata
from trust_pipeline.models.parser.page import Page


class ParsedDocument(VeritasBaseModel):
    """Represents a parsed document containing metadata and extracted pages."""

    filename: str = Field(..., description="Original filename of the uploaded document.")

    document_type: DocumentType = Field(..., description="Type of the uploaded document.")

    metadata: DocumentMetadata = Field(..., description="Metadata extracted from the document.")

    pages: list[Page] = Field(default_factory=list, description="Pages extracted from the document.")

    @computed_field
    @property
    def total_pages(self) -> int:
        """Total number of pages in the document."""
        return len(self.pages)

    @computed_field
    @property
    def text(self) -> str:
        """Concatenated text from all pages."""
        return "\n".join(page.text for page in self.pages)
