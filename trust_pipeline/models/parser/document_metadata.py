"""Document Metadata Model.

Purpose:
---------
Represents document-level metadata extracted from
PDF or DOCX files.

Author:
VeritasAI
"""

from datetime import datetime

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class DocumentMetadata(VeritasBaseModel):
    """Stores metadata associated with a parsed document."""

    title: str | None = Field(default=None, description="Title of the document.")

    author: str | None = Field(default=None, description="Author of the document.")

    subject: str | None = Field(default=None, description="Subject of the document.")

    keywords: str | None = Field(default=None, description="Keywords associated with the document.")

    creator: str | None = Field(default=None, description="Application used to create the document.")

    producer: str | None = Field(default=None, description="Software used to generate the document.")

    creation_date: datetime | None = Field(default=None, description="Document creation timestamp.")

    modification_date: datetime | None = Field(default=None, description="Last modification timestamp.")
