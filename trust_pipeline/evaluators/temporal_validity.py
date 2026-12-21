"""Temporal Validity Evaluator.

Author
------
VeritasAI
"""

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.services.temporal_service import (
    TemporalService,
)


class TemporalValidityEvaluator:
    """Adapter that runs TemporalService on claims from PipelineContext."""

    def __init__(self) -> None:
        """Initialize with a TemporalService instance."""
        self.service = TemporalService()

    def evaluate(
        self,
        context: object,
    ) -> EvaluationResult:
        """Evaluate temporal validity of claims and return an EvaluationResult."""
        return self.service.evaluate(context.claims)
