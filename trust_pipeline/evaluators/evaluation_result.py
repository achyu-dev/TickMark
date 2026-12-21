"""Evaluation Result Model.

Purpose
-------
Represents the output of any evaluator in the Hallucination
Auditor pipeline.

Author
------
VeritasAI
"""

from typing import Any

from pydantic import Field

from trust_pipeline.models.base_model import VeritasBaseModel


class EvaluationResult(VeritasBaseModel):
    """Standard output returned by every evaluator."""

    score: float = Field(..., ge=0.0, le=1.0, description="Normalized evaluator score.")

    details: dict[str, Any] = Field(default_factory=dict, description="Human-readable evaluation details.")

    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional evaluator metadata.")
