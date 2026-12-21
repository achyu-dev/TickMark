"""Verification Result Model.

Purpose:
---------
Represents the result of verifying a claim
against a retrieved evidence chunk.

Author:
VeritasAI
"""

from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel
from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.retrieval.chunk import Chunk
from trust_pipeline.models.verification.verification_label import VerificationLabel


class VerificationResult(VeritasBaseModel):
    """Result of claim verification."""

    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique verification identifier.")

    claim: Claim = Field(..., description="Claim being verified.")

    evidence: Chunk = Field(..., description="Evidence chunk used for verification.")

    label: VerificationLabel = Field(..., description="Verification outcome.")

    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score.")
