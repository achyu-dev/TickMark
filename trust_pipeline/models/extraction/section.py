"""Section Model.

Purpose:
---------
Represents a section heading extracted from a document.

Author:
VeritasAI
"""

from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class Section(VeritasBaseModel):
    """Represents a document section."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the section.")

    title: str = Field(..., min_length=1, description="Section title.")

    page_number: int = Field(..., gt=0, description="Page number where the section begins.")

    level: int = Field(default=1, ge=1, description="Hierarchy level of the section.")

    start_char: int | None = Field(default=None, ge=0, description="Starting character offset.")

    end_char: int | None = Field(default=None, ge=0, description="Ending character offset.")
