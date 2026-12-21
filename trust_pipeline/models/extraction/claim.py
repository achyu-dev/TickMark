"""Claim Model.

Purpose:
---------
Represents a factual claim extracted from a document.

Author:
VeritasAI
"""

from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class Claim(VeritasBaseModel):
    """Represents a factual claim extracted from a document."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the claim.")

    text: str = Field(..., min_length=1, description="Text of the extracted claim.")

    page_number: int = Field(..., gt=0, description="Page number where the claim was found.")

    section: str | None = Field(default=None, description="Document section containing the claim.")

    start_char: int | None = Field(default=None, ge=0, description="Starting character offset within the page.")

    end_char: int | None = Field(default=None, ge=0, description="Ending character offset within the page.")

    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence assigned by the extractor.")
