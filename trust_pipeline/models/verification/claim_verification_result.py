"""Claim Verification Result.

Purpose:
---------
Represents the final verification result for
one claim after evaluating all retrieved evidence.

Author:
VeritasAI
"""

from uuid import uuid4

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel
from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.verification.verification_label import VerificationLabel
from trust_pipeline.models.verification.verification_result import VerificationResult


class ClaimVerificationResult(VeritasBaseModel):
    """Final verification result for one claim."""

    id: str = Field(default_factory=lambda: str(uuid4()))

    claim: Claim

    evidence_results: list[VerificationResult]

    final_label: VerificationLabel

    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    supported_count: int = 0

    contradicted_count: int = 0

    not_enough_info_count: int = 0
