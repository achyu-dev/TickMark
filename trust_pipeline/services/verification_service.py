"""Verification Service.

Purpose
-------
Verifies a claim against retrieved evidence
using batched NLI inference.

Author
------
VeritasAI
"""

from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.retrieval.chunk import Chunk
from trust_pipeline.models.verification.claim_verification_result import (
    ClaimVerificationResult,
)
from trust_pipeline.models.verification.verification_label import (
    VerificationLabel,
)
from trust_pipeline.models.verification.verification_result import (
    VerificationResult,
)
from trust_pipeline.services.nli_service import NLIService


class VerificationService:
    """Verifies a claim against retrieved evidence using batched NLI inference."""

    def __init__(self) -> None:
        """Initialize the verification service with a shared NLI service instance."""
        self.nli = NLIService()

    def verify(
        self,
        claim: Claim,
        evidence_chunks: list[Chunk],
    ) -> ClaimVerificationResult:
        """Verify a claim against evidence chunks and return an aggregated ClaimVerificationResult."""
        # ----------------------------------------
        # Batch NLI Prediction
        # ----------------------------------------

        predictions = self.nli.predict_batch(
            premises=[chunk.text for chunk in evidence_chunks],
            hypotheses=[claim.text for _ in evidence_chunks],
        )

        # ----------------------------------------
        # Convert predictions
        # ----------------------------------------

        results: list[VerificationResult] = []

        for chunk, prediction in zip(
            evidence_chunks,
            predictions,
        ):
            results.append(
                VerificationResult(
                    claim=claim,
                    evidence=chunk,
                    label=prediction["label"],
                    confidence=prediction["confidence"],
                )
            )

        # ----------------------------------------
        # Group Results
        # ----------------------------------------

        supported = [r for r in results if r.label == VerificationLabel.SUPPORTED]

        contradicted = [r for r in results if r.label == VerificationLabel.CONTRADICTED]

        nei = [r for r in results if r.label == VerificationLabel.NOT_ENOUGH_INFO]

        supported_count = len(supported)

        contradicted_count = len(contradicted)

        nei_count = len(nei)

        # ----------------------------------------
        # Strongest Evidence
        # ----------------------------------------

        best_supported = (
            max(
                supported,
                key=lambda x: x.confidence,
            )
            if supported
            else None
        )

        best_contradicted = (
            max(
                contradicted,
                key=lambda x: x.confidence,
            )
            if contradicted
            else None
        )

        # ----------------------------------------
        # Final Decision
        # ----------------------------------------

        if not supported and not contradicted:
            final_label = VerificationLabel.NOT_ENOUGH_INFO

            confidence = max(
                (r.confidence for r in nei),
                default=0.0,
            )

        elif best_contradicted and (best_supported is None or best_contradicted.confidence > best_supported.confidence):
            final_label = VerificationLabel.CONTRADICTED

            confidence = best_contradicted.confidence

        else:
            final_label = VerificationLabel.SUPPORTED

            confidence = best_supported.confidence if best_supported else 0.0

        # ----------------------------------------
        # Return
        # ----------------------------------------

        return ClaimVerificationResult(
            claim=claim,
            evidence_results=results,
            final_label=final_label,
            confidence=confidence,
            supported_count=supported_count,
            contradicted_count=contradicted_count,
            not_enough_info_count=nei_count,
        )
