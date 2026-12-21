"""Chunk Model.

Purpose:
---------
Represents a semantic chunk extracted from a document
for embedding and retrieval.

Author:
VeritasAI
"""

from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class Chunk(VeritasBaseModel):
    """Represents a semantic chunk of a document."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the chunk.")

    text: str = Field(..., min_length=1, description="Chunk text.")

    page_number: int = Field(..., gt=0, description="Page number containing the chunk.")

    chunk_index: int = Field(..., ge=0, description="Sequential chunk number within the document.")

    start_char: int | None = Field(default=None, ge=0, description="Starting character offset within the page.")

    end_char: int | None = Field(default=None, ge=0, description="Ending character offset within the page.")
