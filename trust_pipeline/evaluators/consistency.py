"""Consistency Evaluator.

Author:
VeritasAI
"""

from trust_pipeline.services.consistency_service import (
    ConsistencyService,
)


class ConsistencyEvaluator:
    """Adapter that runs ConsistencyService on claims from PipelineContext."""

    def __init__(self) -> None:
        """Initialize the evaluator with a ConsistencyService instance."""
        self.service = ConsistencyService()

    def evaluate(
        self,
        context: object,
    ) -> object:
        """Evaluate cross-claim consistency and return an EvaluationResult."""
        return self.service.evaluate(context.claims)
