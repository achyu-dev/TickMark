"""Parameter Score.

Represents one evaluator's contribution
to the final trustworthiness score.

Author:
VeritasAI
"""

from pydantic import BaseModel


class ParameterScore(BaseModel):
    """Pydantic model representing one evaluator's contribution to the overall score."""

    name: str

    score: float

    weight: float

    normalized_weight: float

    weighted_score: float

    enabled: bool
