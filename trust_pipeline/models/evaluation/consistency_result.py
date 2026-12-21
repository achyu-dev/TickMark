"""Consistency evaluation result models."""

from pydantic import BaseModel


class ConsistencyClaimResult(BaseModel):
    """Pydantic model for a single claim-pair consistency result."""

    claim_1: str
    claim_2: str
    relation: str
    confidence: float


class ConsistencyResult(BaseModel):
    """Pydantic model for aggregate consistency evaluation results."""

    score: float
    supported: int
    contradicted: int
    neutral: int
    total_pairs: int
    results: list[ConsistencyClaimResult]
