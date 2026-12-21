"""Extracted Document Model.

Purpose:
---------
Represents all structured information extracted
from a parsed document.

Author:
VeritasAI
"""

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel
from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.extraction.entity import Entity
from trust_pipeline.models.extraction.reference import Reference
from trust_pipeline.models.extraction.section import Section
from trust_pipeline.models.extraction.url import URL


class ExtractedDocument(VeritasBaseModel):
    """Container for all extracted information."""

    claims: list[Claim] = Field(default_factory=list, description="Extracted claims.")

    references: list[Reference] = Field(default_factory=list, description="Extracted references.")

    urls: list[URL] = Field(default_factory=list, description="Extracted URLs.")

    sections: list[Section] = Field(default_factory=list, description="Extracted sections.")

    entities: list[Entity] = Field(default_factory=list, description="Extracted entities.")
