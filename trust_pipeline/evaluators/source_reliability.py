"""Source Reliability Evaluator.

Author
------
VeritasAI
"""

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.services.source_reliability_service import (
    SourceReliabilityService,
)


class SourceReliabilityEvaluator:
    """Adapter that scores source reliability from references and URLs in PipelineContext."""

    def __init__(self) -> None:
        """Initialize with a SourceReliabilityService instance."""
        self.service = SourceReliabilityService()

    def evaluate(
        self,
        context: object,
    ) -> EvaluationResult:
        """Evaluate source reliability and return an EvaluationResult."""
        return self.service.evaluate(
            references=context.references,
            urls=context.urls,
        )
