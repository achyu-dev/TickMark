"""Page Model.

Purpose:
---------
Represents a single page extracted from a document.

Author:
VeritasAI
"""

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class Page(VeritasBaseModel):
    """Represents a single page of a parsed document."""

    page_number: int = Field(..., gt=0, description="Page number within the document.")

    text: str = Field(..., description="Extracted text content of the page.")

    width: float = Field(..., gt=0, description="Width of the page in points.")

    height: float = Field(..., gt=0, description="Height of the page in points.")
