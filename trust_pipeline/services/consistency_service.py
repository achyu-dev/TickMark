"""Consistency Service.

Purpose:
---------
Checks whether claims inside the same document
contradict one another.

Author:
VeritasAI
"""

import re

from sentence_transformers.util import cos_sim

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.models.evaluation.consistency_result import (
    ConsistencyClaimResult,
)
from trust_pipeline.services.model_manager import (
    ModelManager,
)
from trust_pipeline.services.nli_service import (
    NLIService,
)


class ConsistencyService:
    """Checks whether claims inside the same document contradict one another."""

    SIMILARITY_THRESHOLD = 0.75

    DUPLICATE_THRESHOLD = 0.98

    TOP_K = 3

    def __init__(self) -> None:
        """Initialize the consistency service with embedding and NLI models."""
        self.embedder = ModelManager.get_embedding_model()

        self.nli = NLIService()

    def evaluate(  # noqa: C901
        self,
        claims: list,
    ) -> object:
        """Evaluate cross-claim consistency using NLI and return an EvaluationResult."""
        if len(claims) < 2:
            return EvaluationResult(
                score=1.0,
                details={
                    "supported": 0,
                    "contradicted": 0,
                    "neutral": 0,
                    "total_pairs": 0,
                },
                metadata={"results": []},
            )

        texts = [claim.text for claim in claims]

        embeddings = self.embedder.encode(
            texts,
            convert_to_tensor=True,
            normalize_embeddings=True,
            batch_size=64,
            show_progress_bar=False,
        )

        similarity_matrix = cos_sim(
            embeddings,
            embeddings,
        )

        supported = 0

        contradicted = 0

        neutral = 0

        results = []

        prediction_cache = {}

        for i in range(len(claims)):
            similarities = similarity_matrix[i]

            top_indices = similarities.argsort(descending=True)[1 : self.TOP_K + 1]

            for j in top_indices.tolist():
                if j <= i:
                    continue

                similarity = similarities[j].item()

                if similarity > self.DUPLICATE_THRESHOLD:
                    continue

                numbers1 = re.findall(
                    r"\d[\d,]*",
                    claims[i].text,
                )

                numbers2 = re.findall(
                    r"\d[\d,]*",
                    claims[j].text,
                )

                has_numbers = bool(numbers1 and numbers2)

                if similarity < self.SIMILARITY_THRESHOLD and not has_numbers:
                    continue

                if len(claims[i].text.split()) < 5 or len(claims[j].text.split()) < 5:
                    continue

                cache_key = tuple(
                    sorted(
                        (
                            claims[i].text,
                            claims[j].text,
                        )
                    )
                )

                if cache_key in prediction_cache:
                    prediction = prediction_cache[cache_key]

                else:
                    prediction = self.nli.predict(
                        premise=claims[i].text,
                        hypothesis=claims[j].text,
                    )

                    prediction_cache[cache_key] = prediction

                label = prediction["label"]

                confidence = prediction["confidence"]

                if label == "supported":
                    supported += 1

                    relation = "Supported"

                elif label == "contradicted":
                    if numbers1 and numbers2 and numbers1 != numbers2:
                        confidence = max(
                            confidence,
                            0.99,
                        )

                    contradicted += 1

                    relation = "Contradicted"

                else:
                    neutral += 1

                    relation = "Neutral"

                results.append(
                    ConsistencyClaimResult(
                        claim_1=claims[i].text,
                        claim_2=claims[j].text,
                        relation=relation,
                        confidence=round(
                            confidence,
                            3,
                        ),
                    )
                )

        penalty = contradicted * 0.15

        score = max(
            0.0,
            1.0 - penalty,
        )

        score = round(
            score,
            3,
        )

        results.sort(
            key=lambda x: (
                x.relation != "Contradicted",
                -x.confidence,
            )
        )

        return EvaluationResult(
            score=score,
            details={
                "supported": supported,
                "contradicted": contradicted,
                "neutral": neutral,
                "total_pairs": len(results),
            },
            metadata={
                "results": results,
            },
        )
