"""Domain claim evaluation result models."""

from pydantic import BaseModel


class DomainClaimResult(BaseModel):
    """Pydantic model for a single claim's domain alignment result."""

    claim: str

    similarity: float

    score: float

    alignment: str

    aligned: bool

    reason: str

    claim_type: str
