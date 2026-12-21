"""Domain alignment evaluation result models."""

from pydantic import BaseModel

from trust_pipeline.models.evaluation.domain_claim_result import DomainClaimResult


class DomainAlignmentResult(BaseModel):
    """Pydantic model for domain alignment evaluation results."""

    score: float

    aligned_claims: int

    partially_aligned_claims: int

    off_topic_claims: int

    results: list[DomainClaimResult]
