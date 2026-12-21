"""Trustworthiness Result.

Represents the final trustworthiness
evaluation result of a document.

Author:
VeritasAI
"""

from typing import Any

from trust_pipeline.models.base_model import VeritasBaseModel
from trust_pipeline.models.scoring.parameter_score import (
    ParameterScore,
)


class TrustworthinessResult(VeritasBaseModel):
    """Final output of Trustworthiness Engine."""

    final_score: float

    parameters: list[ParameterScore]

    summary: dict[str, Any] = {}

    recommendations: list[str] = []

    document_id: str | None = None
