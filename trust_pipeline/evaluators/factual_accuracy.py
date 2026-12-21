"""Factual Accuracy Evaluator.

Purpose
-------
Evaluates factual accuracy by verifying extracted claims
against retrieved evidence stored in the PipelineContext.

Author
------
VeritasAI
"""

from typing import TYPE_CHECKING

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.models.verification.verification_label import (
    VerificationLabel,
)
from trust_pipeline.services.verification_service import (
    VerificationService,
)

if TYPE_CHECKING:
    from trust_pipeline.models.verification.claim_verification_result import (
        ClaimVerificationResult,
    )


class FactualAccuracyEvaluator:
    """Evaluates factual accuracy using claims and retrieved evidence from PipelineContext."""

    def __init__(
        self,
        verification_service: VerificationService | None = None,
        supported_weight: float = 1.0,
        nei_weight: float = 0.5,
        contradicted_weight: float = 0.0,
    ) -> None:
        """Initialize with optional VerificationService and NLI label weights."""
        self.verification_service = verification_service if verification_service else VerificationService()

        self.supported_weight = supported_weight

        self.nei_weight = nei_weight

        self.contradicted_weight = contradicted_weight

    def evaluate(
        self,
        context: object,
        top_k: int = 5,
    ) -> EvaluationResult:
        """Verify every claim against retrieved evidence and calculate factual accuracy score."""
        claims = context.claims

        retrieval_service = context.retrieval_service

        chunks = context.chunks

        claim_results: list[ClaimVerificationResult] = []

        supported = 0

        contradicted = 0

        not_enough_info = 0

        # -----------------------------------------
        # Verify each claim
        # -----------------------------------------

        for claim in claims:
            evidence = retrieval_service.retrieve(
                claim=claim,
                chunks=chunks,
                top_k=top_k,
            )

            verification = self.verification_service.verify(
                claim=claim,
                evidence_chunks=evidence,
            )

            claim_results.append(verification)

            if verification.final_label == VerificationLabel.SUPPORTED:
                supported += 1

            elif verification.final_label == VerificationLabel.CONTRADICTED:
                contradicted += 1

            else:
                not_enough_info += 1

        total_claims = len(claims)

        # -----------------------------------------
        # Calculate score
        # -----------------------------------------

        if total_claims == 0:
            score = 0.0

        else:
            score = (
                (supported * self.supported_weight)
                + (not_enough_info * self.nei_weight)
                + (contradicted * self.contradicted_weight)
            ) / total_claims

        # -----------------------------------------
        # Return common evaluator result
        # -----------------------------------------

        return EvaluationResult(
            score=round(score, 3),
            details={
                "supported_claims": supported,
                "contradicted_claims": contradicted,
                "not_enough_information_claims": not_enough_info,
                "total_claims": total_claims,
            },
            metadata={
                "claim_results": claim_results,
            },
        )
