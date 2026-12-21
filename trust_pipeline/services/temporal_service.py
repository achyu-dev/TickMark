"""Temporal Validity Service.

Checks whether claims are temporally valid.

Author:
VeritasAI
"""

import re
from datetime import datetime

from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)
from trust_pipeline.models.evaluation.temporal_claim_result import (
    TemporalClaimResult,
)


class TemporalService:
    """Evaluates the temporal validity of extracted claims based on year mentions."""

    YEAR_PATTERN = re.compile(r"\b(19\d{2}|20\d{2}|21\d{2})\b")

    CURRENT_WORDS = {
        "today",
        "currently",
        "presently",
        "recently",
        "latest",
        "now",
        "this year",
        "at present",
        "as of",
        "to date",
    }

    FUTURE_WORDS = {
        "will",
        "forecast",
        "projected",
        "expected",
        "anticipates",
        "future",
        "next year",
        "by 2030",
    }

    def __init__(self) -> None:
        """Initialize the temporal service with the current year."""
        self.current_year = datetime.now().year

    def evaluate(  # noqa: C901
        self,
        claims: list,
    ) -> object:
        """Evaluate temporal validity for a list of claims."""
        results = []

        current = 0

        outdated = 0

        future = 0

        undated = 0

        scores = []

        for claim in claims:
            text = claim.text

            lower = text.lower()

            lower = re.sub(
                r"\s+",
                " ",
                lower,
            )

            years = [int(y) for y in self.YEAR_PATTERN.findall(text)]

            if years:
                year = max(years)

                age = self.current_year - year

                if year > self.current_year:
                    if any(word in lower for word in self.FUTURE_WORDS):
                        score = 0.90

                        status = "future_prediction"

                        reason = "Future prediction"

                    else:
                        score = 0.20

                        status = "future_date"

                        reason = "Future factual claim"

                    future += 1

                else:
                    if age <= 1:
                        score = 1.00

                        status = "current"

                        reason = "Very recent information"

                        current += 1

                    elif age <= 2:
                        score = 0.90

                        status = "current"

                        reason = "Recent information"

                        current += 1

                    elif age <= 5:
                        score = 0.80

                        status = "slightly_old"

                        reason = "Information may require verification"

                        outdated += 1

                    elif age <= 10:
                        score = 0.60

                        status = "old"

                        reason = "Old information"

                        outdated += 1

                    else:
                        score = 0.30

                        status = "very_old"

                        reason = "Very old information"

                        outdated += 1

                results.append(
                    TemporalClaimResult(
                        claim=text,
                        detected_year=year,
                        age_years=abs(age),
                        status=status,
                        score=score,
                        reason=reason,
                    )
                )

                scores.append(score)

                continue

            if self._contains_current_reference(text):
                score = 1.0

                current += 1

                results.append(
                    TemporalClaimResult(
                        claim=text,
                        detected_year=None,
                        age_years=None,
                        status="current_reference",
                        score=score,
                        reason="Relative current reference",
                    )
                )

                scores.append(score)

                continue

            statistical_words = {
                "million",
                "billion",
                "%",
                "percent",
                "employees",
                "companies",
                "organizations",
                "gcc",
                "usd",
                "crore",
                "lakh",
                "market",
                "revenue",
                "growth",
                "population",
            }

            contains_number = bool(re.search(r"\d", text))

            contains_stat = any(word in lower for word in statistical_words)

            if contains_number or contains_stat:
                score = 0.65

                status = "undated_statistical_claim"

                reason = "Statistical claim without temporal reference"

            else:
                score = 0.95

                status = "timeless_fact"

                reason = "General domain knowledge"

            undated += 1

            scores.append(score)

            results.append(
                TemporalClaimResult(
                    claim=text,
                    detected_year=None,
                    age_years=None,
                    status=status,
                    score=score,
                    reason=reason,
                )
            )

        if scores:
            final_score = round(
                sum(scores) / len(scores),
                3,
            )

        else:
            final_score = 1.0

        return EvaluationResult(
            score=final_score,
            details={
                "current_claims": current,
                "outdated_claims": outdated,
                "future_claims": future,
                "undated_claims": undated,
            },
            metadata={
                "results": results,
            },
        )

    def _contains_current_reference(
        self,
        text: str,
    ) -> bool:
        text = text.lower()

        for word in self.CURRENT_WORDS:
            if " " in word:
                if word in text:
                    return True

            else:
                if re.search(
                    rf"\b{re.escape(word)}\b",
                    text,
                ):
                    return True

        return False
