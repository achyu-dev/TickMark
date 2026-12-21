"""Source Existence Evaluator.

Purpose
-------
Checks whether extracted references and URLs actually exist.

Author
------
VeritasAI
"""

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.services.source_verification_service import (
    SourceVerificationService,
)


class SourceExistenceEvaluator:
    """Checks whether extracted references and URLs actually exist."""

    def __init__(
        self,
        verification_service: object = None,
    ) -> None:
        """Initialize with an optional SourceVerificationService instance."""
        self.verification_service = verification_service if verification_service else SourceVerificationService()

    def evaluate(
        self,
        context: object,
    ) -> EvaluationResult:
        """Verify all references and URLs from context and return an EvaluationResult."""
        references = context.references

        urls = context.urls

        reference_results = []

        url_results = []

        # Verify references

        for reference in references:
            result = self.verification_service.verify_reference(reference)

            result["reference"] = reference.name

            reference_results.append(result)

        # Verify URLs

        for url in urls:
            result = self.verification_service.verify_url(url)

            result["url"] = str(url.url)

            url_results.append(result)

        reference_score = (
            sum(r["score"] for r in reference_results) / len(reference_results) if reference_results else 1.0
        )

        url_score = sum(r["score"] for r in url_results) / len(url_results) if url_results else 1.0

        final_score = round((reference_score + url_score) / 2, 3)

        return EvaluationResult(
            score=final_score,
            details={
                "reference_score": round(reference_score, 3),
                "url_score": round(url_score, 3),
                "references_found": len(references),
                "urls_found": len(urls),
            },
            metadata={
                "reference_results": reference_results,
                "url_results": url_results,
            },
        )
