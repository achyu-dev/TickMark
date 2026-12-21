"""URL Model.

Purpose:
---------
Represents a URL extracted from a document.

Author:
VeritasAI
"""

from uuid import uuid4

from pydantic import Field, HttpUrl

from trust_pipeline.models.base_model import VeritasBaseModel


class URL(VeritasBaseModel):
    """Represents a URL extracted from a document."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the URL.")

    url: HttpUrl = Field(..., description="Extracted URL.")

    page_number: int = Field(..., gt=0, description="Page number where the URL was found.")

    start_char: int | None = Field(default=None, ge=0, description="Starting character offset within the page.")

    end_char: int | None = Field(default=None, ge=0, description="Ending character offset within the page.")

    scheme: str = Field(default="https", description="URL scheme (http/https).")
