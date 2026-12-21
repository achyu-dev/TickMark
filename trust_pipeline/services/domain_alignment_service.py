"""Domain Alignment Service.

Purpose
-------
Checks whether extracted claims belong to the same
domain as the source document.

Author
------
VeritasAI
"""

import re

from sentence_transformers import util

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.models.evaluation.domain_claim_result import (
    DomainClaimResult,
)
from trust_pipeline.services.model_manager import (
    ModelManager,
)


class DomainAlignmentService:
    """Evaluates whether extracted claims align with the document's domain."""

    SIMILARITY_WEIGHT = 0.75

    KEYWORD_WEIGHT = 0.25

    ALIGNED_THRESHOLD = 0.55

    PARTIAL_THRESHOLD = 0.35

    def __init__(self) -> None:
        """Initialize the domain alignment service and load the embedding model."""
        self.model = ModelManager.get_embedding_model()

    # --------------------------------------------------
    # TEXT CLEANING
    # --------------------------------------------------

    @staticmethod
    def clean_text(text: str) -> str:
        """Lowercase and normalize text for domain profile comparisons."""
        text = text.lower()

        text = re.sub(
            r"[^a-z0-9\s]",
            " ",
            text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    # --------------------------------------------------
    # BUILD DOMAIN PROFILE
    # --------------------------------------------------

    def build_domain_profile(
        self,
        document: object,
    ) -> str:
        """Build a representative text profile from the parsed document."""
        text = self.clean_text(document.text)

        sentences = [sentence.strip() for sentence in text.split(".") if len(sentence.strip()) > 40]

        if not sentences:
            return text

        if len(sentences) > 30:
            selected = sentences[:15] + sentences[-15:]

        else:
            selected = sentences

        return " ".join(selected)

    # --------------------------------------------------
    # KEYWORD OVERLAP
    # --------------------------------------------------

    @staticmethod
    def keyword_overlap(
        claim: str,
        domain: str,
    ) -> float:
        """Return the fraction of claim words that appear in the domain profile."""
        claim_words = set(claim.lower().split())

        domain_words = set(domain.lower().split())

        if not claim_words:
            return 0.0

        common = claim_words & domain_words

        return len(common) / len(claim_words)

    # --------------------------------------------------
    # GENERIC PENALTY
    # --------------------------------------------------

    @staticmethod
    def generic_sentence_penalty(text: str) -> float:
        """Return a penalty score if text matches generic/boilerplate patterns."""
        patterns = [
            "publicly available reports",
            "various reports",
            "analyst opinions",
            "information has been compiled",
            "compiled from",
            "the findings are based",
            "this report provides",
            "this document contains",
        ]

        text = text.lower()

        for pattern in patterns:
            if pattern in text:
                return 0.25

        return 0.0

    # --------------------------------------------------
    # SCORE CALCULATION
    # --------------------------------------------------

    def calculate_score(
        self,
        similarity: float,
        keyword_score: float,
        penalty: float,
    ) -> float:
        """Compute weighted alignment score from similarity, keyword overlap, and penalty."""
        score = self.SIMILARITY_WEIGHT * similarity + self.KEYWORD_WEIGHT * keyword_score

        score -= penalty

        return round(
            max(0.0, min(score, 1.0)),
            3,
        )

    # --------------------------------------------------
    # CLASSIFICATION
    # --------------------------------------------------

    def classify(
        self,
        score: float,
    ) -> tuple:
        """Classify a domain alignment score as ALIGNED, PARTIALLY_ALIGNED, or OFF_TOPIC."""
        if score >= self.ALIGNED_THRESHOLD:
            return (
                "ALIGNED",
                True,
                "Claim strongly matches document domain",
            )

        if score >= self.PARTIAL_THRESHOLD:
            return (
                "PARTIALLY_ALIGNED",
                False,
                "Claim partially matches document domain",
            )

        return (
            "OFF_TOPIC",
            False,
            "Claim does not match document domain",
        )

    # --------------------------------------------------
    # MAIN EVALUATION
    # --------------------------------------------------

    def evaluate(
        self,
        claims: list,
        document: object,
    ) -> object:
        """Evaluate domain alignment for all extracted claims."""
        if not claims:
            return EvaluationResult(
                score=1.0,
                details={
                    "aligned_claims": 0,
                    "partially_aligned_claims": 0,
                    "off_topic_claims": 0,
                },
                metadata={"results": []},
            )

        domain_profile = self.build_domain_profile(document)

        domain_embedding = self.model.encode(
            domain_profile,
            convert_to_tensor=True,
            normalize_embeddings=True,
        )

        claim_texts = [claim.text for claim in claims]

        claim_embeddings = self.model.encode(
            claim_texts,
            convert_to_tensor=True,
            normalize_embeddings=True,
            batch_size=64,
            show_progress_bar=False,
        )

        results = []

        aligned = 0

        partial = 0

        off = 0

        total_score = 0.0

        for claim, embedding in zip(
            claims,
            claim_embeddings,
        ):
            similarity = float(
                util.cos_sim(
                    embedding,
                    domain_embedding,
                )[0][0]
            )

            keyword_score = self.keyword_overlap(
                claim.text,
                domain_profile,
            )

            penalty = self.generic_sentence_penalty(claim.text)

            score = self.calculate_score(
                similarity,
                keyword_score,
                penalty,
            )

            alignment, aligned_flag, reason = self.classify(score)

            if alignment == "ALIGNED":
                aligned += 1

            elif alignment == "PARTIALLY_ALIGNED":
                partial += 1

            else:
                off += 1

            total_score += score

            results.append(
                DomainClaimResult(
                    claim=claim.text,
                    similarity=round(
                        similarity,
                        3,
                    ),
                    score=score,
                    alignment=alignment,
                    aligned=aligned_flag,
                    reason=reason,
                    claim_type="semantic",
                )
            )

        final_score = round(
            total_score / len(results),
            3,
        )

        results.sort(
            key=lambda x: (
                x.alignment != "OFF_TOPIC",
                -x.score,
            )
        )

        return EvaluationResult(
            score=final_score,
            details={
                "aligned_claims": aligned,
                "partially_aligned_claims": partial,
                "off_topic_claims": off,
            },
            metadata={
                "results": results,
            },
        )
