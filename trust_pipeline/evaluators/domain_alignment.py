"""Domain Alignment Evaluator.

Author:
VeritasAI
"""

from trust_pipeline.services.domain_alignment_service import (
    DomainAlignmentService,
)


class DomainAlignmentEvaluator:
    """Adapter that runs DomainAlignmentService on claims and document from PipelineContext."""

    def __init__(self) -> None:
        """Initialize the evaluator with a DomainAlignmentService instance."""
        self.service = DomainAlignmentService()

    def evaluate(
        self,
        context: object,
    ) -> object:
        """Evaluate domain alignment and return an EvaluationResult."""
        return self.service.evaluate(
            claims=context.claims,
            document=context.document,
        )
