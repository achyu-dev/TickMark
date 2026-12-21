"""NLI Service.

Purpose
-------
Performs Natural Language Inference using a
single shared DeBERTa model.

Supports:
- Single prediction
- Batch prediction

Author
------
VeritasAI
"""

import torch

from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.retrieval.chunk import Chunk
from trust_pipeline.models.verification.verification_label import (
    VerificationLabel,
)
from trust_pipeline.models.verification.verification_result import (
    VerificationResult,
)
from trust_pipeline.services.model_manager import ModelManager


class NLIService:
    """Singleton NLI service.

    Uses the shared model loaded by ModelManager.
    """

    def __init__(self) -> None:
        """Load the shared NLI tokenizer and model from ModelManager."""
        self.tokenizer, self.model = ModelManager.get_nli_model()

        self.model.eval()

    # ----------------------------------------------------
    # INTERNAL LABEL CONVERSION
    # ----------------------------------------------------

    @staticmethod
    def _convert_label(
        prediction: str,
    ) -> object:
        """Map a raw model label string to a VerificationLabel enum value."""
        prediction = prediction.lower()

        if "entail" in prediction:
            return VerificationLabel.SUPPORTED

        if "contrad" in prediction:
            return VerificationLabel.CONTRADICTED

        return VerificationLabel.NOT_ENOUGH_INFO

    # ----------------------------------------------------
    # SINGLE PREDICTION
    # ----------------------------------------------------

    def verify(
        self,
        claim: Claim,
        evidence: Chunk,
    ) -> VerificationResult:
        """Verify a single claim against an evidence chunk and return a VerificationResult."""
        result = self.predict_batch(
            premises=[evidence.text],
            hypotheses=[claim.text],
        )[0]

        return VerificationResult(
            claim=claim,
            evidence=evidence,
            label=result["label"],
            confidence=result["confidence"],
        )

    # ----------------------------------------------------
    # GENERIC SINGLE TEXT PREDICTION
    # ----------------------------------------------------

    def predict(
        self,
        premise: str,
        hypothesis: str,
    ) -> dict:
        """Run NLI inference on a single premise/hypothesis pair."""
        return self.predict_batch(
            premises=[premise],
            hypotheses=[hypothesis],
        )[0]
        # ----------------------------------------------------

    # BATCH PREDICTION
    # ----------------------------------------------------

    def predict_batch(
        self,
        premises: list[str],
        hypotheses: list[str],
    ) -> list[dict]:
        """Run batched NLI inference and return a list of label/confidence dicts."""
        if len(premises) != len(hypotheses):
            raise ValueError("premises and hypotheses must have equal length.")

        if not premises:
            return []

        inputs = self.tokenizer(
            premises,
            hypotheses,
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors="pt",
        )

        with torch.no_grad():
            outputs = self.model(**inputs)

        probabilities = torch.softmax(
            outputs.logits,
            dim=1,
        )

        predictions = torch.argmax(
            probabilities,
            dim=1,
        )

        results = []

        id2label = self.model.config.id2label

        for i in range(len(predictions)):
            prediction = id2label[predictions[i].item()]

            confidence = probabilities[i, predictions[i]].item()

            results.append(
                {
                    "label": self._convert_label(prediction),
                    "confidence": confidence,
                }
            )

        return results
        # ----------------------------------------------------

    # BATCH STRING PREDICTION
    # ----------------------------------------------------

    def predict_batch_strings(
        self,
        premises: list[str],
        hypotheses: list[str],
    ) -> list[dict]:
        """Return labels as strings (supported / contradicted / neutral).

        Same as predict_batch but converts VerificationLabel to plain strings.

        Used by ConsistencyService and
        DomainAlignmentService.
        """
        raw_results = self.predict_batch(
            premises=premises,
            hypotheses=hypotheses,
        )

        results = []

        for item in raw_results:
            if item["label"] == VerificationLabel.SUPPORTED:
                label = "supported"

            elif item["label"] == VerificationLabel.CONTRADICTED:
                label = "contradicted"

            else:
                label = "neutral"

            results.append(
                {
                    "label": label,
                    "confidence": item["confidence"],
                }
            )

        return results
