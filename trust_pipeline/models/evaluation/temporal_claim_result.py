"""Temporal claim evaluation result models."""

from pydantic import BaseModel


class TemporalClaimResult(BaseModel):
    """Pydantic model for a single claim's temporal validity result."""

    claim: str

    detected_year: int | None

    age_years: int | None

    status: str

    score: float

    reason: str
