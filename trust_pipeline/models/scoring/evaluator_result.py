"""Evaluator Result.

Standard output format for all evaluators.

Author:
VeritasAI
"""

from pydantic import BaseModel


class EvaluatorResult(BaseModel):
    """Pydantic model for a single evaluator's output score and optional notes."""

    score: float

    evidence: str | None = None

    notes: str | None = None
