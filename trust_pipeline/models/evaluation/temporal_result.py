"""Temporal evaluation result models."""

from pydantic import BaseModel

from trust_pipeline.models.evaluation.temporal_claim_result import (
    TemporalClaimResult,
)


class TemporalResult(BaseModel):
    """Pydantic model for aggregate temporal validity evaluation results."""

    score: float

    current_claims: int

    outdated_claims: int

    future_claims: int

    undated_claims: int

    results: list[TemporalClaimResult]
