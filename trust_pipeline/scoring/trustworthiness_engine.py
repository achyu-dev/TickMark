"""Trustworthiness Engine.

Runs every enabled evaluator and computes
the overall trustworthiness score.

Author:
VeritasAI
"""

from trust_pipeline.evaluators.consistency import (
    ConsistencyEvaluator,
)
from trust_pipeline.evaluators.domain_alignment import (
    DomainAlignmentEvaluator,
)
from trust_pipeline.evaluators.factual_accuracy import (
    FactualAccuracyEvaluator,
)
from trust_pipeline.evaluators.source_existence import (
    SourceExistenceEvaluator,
)
from trust_pipeline.evaluators.source_reliability import (
    SourceReliabilityEvaluator,
)
from trust_pipeline.evaluators.temporal_validity import (
    TemporalValidityEvaluator,
)
from trust_pipeline.extractors.claim_extractor import ClaimExtractor
from trust_pipeline.extractors.reference_extractor import ReferenceExtractor
from trust_pipeline.extractors.url_extractor import URLExtractor
from trust_pipeline.models.pipeline.pipeline_context import PipelineContext
from trust_pipeline.models.scoring.parameter_score import ParameterScore
from trust_pipeline.models.scoring.trustworthiness_result import (
    TrustworthinessResult,
)
from trust_pipeline.scoring.weight_normalizer import WeightNormalizer
from trust_pipeline.scoring.weighted_scorer import WeightedScorer
from trust_pipeline.services.chunk_service import ChunkService
from trust_pipeline.services.embedding_service import EmbeddingService
from trust_pipeline.services.faiss_service import FAISSService
from trust_pipeline.services.retrieval_service import RetrievalService


class TrustworthinessEngine:
    """Orchestrates all evaluators and computes the overall trustworthiness score."""

    def __init__(self) -> None:
        """Initialize all extractors, services, and evaluators."""
        self.claim_extractor = ClaimExtractor()

        self.reference_extractor = ReferenceExtractor()

        self.url_extractor = URLExtractor()

        self.chunk_service = ChunkService()

        self.embedding_service = EmbeddingService()

        self.faiss_service = FAISSService()

        self.evaluators = {
            "factual_accuracy": FactualAccuracyEvaluator(),
            "source_existence": SourceExistenceEvaluator(),
            "source_reliability": SourceReliabilityEvaluator(),
            "consistency": ConsistencyEvaluator(),
            "temporal_validity": TemporalValidityEvaluator(),
            "domain_alignment": DomainAlignmentEvaluator(),
        }

    def evaluate(
        self,
        document: object,
        enabled: list,
        weights: dict,
    ) -> object:
        """Run all enabled evaluators and return a TrustworthinessResult."""
        # ----------------------------------------------------
        # Shared preprocessing (runs ONLY ONCE)
        # ----------------------------------------------------

        claims = self.claim_extractor.extract(document)

        references = self.reference_extractor.extract(document)

        urls = self.url_extractor.extract(document)

        chunks = self.chunk_service.chunk(document)

        embeddings = self.embedding_service.embed_chunks(chunks)

        self.faiss_service.build(embeddings)

        retrieval_service = RetrievalService(
            embedding_service=self.embedding_service,
            faiss_service=self.faiss_service,
        )

        context = PipelineContext(
            document=document,
            claims=claims,
            chunks=chunks,
            retrieval_service=retrieval_service,
            references=references,
            urls=urls,
            embeddings=embeddings,
        )

        # ----------------------------------------------------
        # Normalize weights
        # ----------------------------------------------------

        normalized = WeightNormalizer.normalize(
            weights,
            enabled,
        )

        parameter_results = []

        raw_scores = {}

        recommendations = []

        for name in enabled:
            result = self.evaluators[name].evaluate(context)

            score = float(result.score)

            raw_scores[name] = score

            if score < 0.50:
                recommendations.append(f"{name.replace('_', ' ').title()} needs immediate attention.")

            elif score < 0.75:
                recommendations.append(f"Review {name.replace('_', ' ')}.")

            parameter_results.append(
                ParameterScore(
                    name=name,
                    score=score,
                    weight=weights[name],
                    normalized_weight=normalized[name],
                    weighted_score=round(
                        score * normalized[name],
                        3,
                    ),
                    enabled=True,
                )
            )

        final_score = WeightedScorer.compute(
            raw_scores,
            normalized,
        )

        summary = {
            "evaluators_used": len(enabled),
            "average_parameter_score": round(
                sum(raw_scores.values()) / len(raw_scores),
                3,
            ),
            "highest_score": max(raw_scores.values()),
            "lowest_score": min(raw_scores.values()),
        }

        return TrustworthinessResult(
            final_score=final_score,
            parameters=parameter_results,
            summary=summary,
            recommendations=recommendations,
        )
