"""Weight Normalizer.

Purpose:
---------
Normalizes the weights of only the enabled
evaluation parameters.

Author:
VeritasAI
"""


class WeightNormalizer:
    """Normalize weights so they always sum to 1."""

    @staticmethod
    def normalize(
        weights: dict[str, float],
        enabled: list[str],
    ) -> dict[str, float]:
        """Normalize only the enabled parameter weights so they sum to 1.0."""
        # Keep only enabled parameters
        active = {name: weights[name] for name in enabled if name in weights}

        total = sum(active.values())

        # Avoid division by zero
        if total <= 0:
            equal = 1 / len(enabled)

            return {name: equal for name in enabled}

        return {name: value / total for name, value in active.items()}
