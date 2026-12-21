"""Reference Model.

Purpose:
---------
Represents a reference/source extracted from a document.

Author:
VeritasAI
"""

from enum import StrEnum
from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class ReferenceType(StrEnum):
    """Supported reference categories."""

    ORGANIZATION = "Organization"
    GOVERNMENT = "Government"
    JOURNAL = "Journal"
    BOOK = "Book"
    WEBSITE = "Website"
    REPORT = "Report"
    UNKNOWN = "Unknown"


class Reference(VeritasBaseModel):
    """Represents a reference extracted from a document."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the reference.")

    name: str = Field(..., min_length=1, description="Name of the extracted reference.")

    page_number: int = Field(..., gt=0, description="Page number where the reference was found.")

    start_char: int | None = Field(default=None, ge=0, description="Starting character offset within the page.")

    end_char: int | None = Field(default=None, ge=0, description="Ending character offset within the page.")

    reference_type: ReferenceType = Field(
        default=ReferenceType.UNKNOWN, description="Category of the extracted reference."
    )
