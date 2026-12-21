"""Entity Model.

Purpose:
---------
Represents a named entity extracted from a document.

Author:
VeritasAI
"""

from enum import StrEnum
from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class EntityType(StrEnum):
    """Supported entity categories."""

    PERSON = "Person"
    ORGANIZATION = "Organization"
    LOCATION = "Location"
    COUNTRY = "Country"
    DATE = "Date"
    NUMBER = "Number"
    PERCENTAGE = "Percentage"
    MONEY = "Money"
    UNKNOWN = "Unknown"


class Entity(VeritasBaseModel):
    """Represents an entity extracted from a document."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the entity.")

    text: str = Field(..., min_length=1, description="Extracted entity text.")

    entity_type: EntityType = Field(default=EntityType.UNKNOWN, description="Type of the extracted entity.")

    page_number: int = Field(..., gt=0, description="Page number where the entity was found.")

    start_char: int | None = Field(default=None, ge=0, description="Starting character offset.")

    end_char: int | None = Field(default=None, ge=0, description="Ending character offset.")
