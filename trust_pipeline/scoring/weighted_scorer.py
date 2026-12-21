"""Weighted Scorer.

Purpose:
---------
Computes the weighted trustworthiness score.

Author:
VeritasAI
"""


class WeightedScorer:
    """Computes a single weighted trustworthiness score from parameter scores and weights."""

    @staticmethod
    def compute(
        scores: dict[str, float],
        weights: dict[str, float],
    ) -> float:
        """Compute the weighted sum of parameter scores."""
        total = 0.0

        for parameter, score in scores.items():
            weight = weights.get(parameter, 0.0)

            total += score * weight

        return round(total, 3)
