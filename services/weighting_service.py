"""weighting_service.py.

Central, modular weighting engine for TickMark.

Lets the user pick any subset of the 4 primary parameters and assign
custom (or auto-equal) weights to each. Each primary parameter's weight is
then split equally (by default) across its 6 sub-parameters, and the final
trustworthiness score is the weighted sum of the selected module scores.

Design notes
------------
- pii_service.py / source_service.py (and future hallucination_service.py /
  plagiarism_service.py) each compute their OWN 0-1 module score using
  `relative_subweights()` — fractions that sum to 1.0 for that module alone.
  This keeps each service self-contained and testable in isolation.
- app.py then combines those independent module scores into the final
  auditor score using `compute_final_score()`, weighted by the user's
  primary-parameter allocation (which also sums to 1.0, across modules).
- Adding a 5th primary parameter later only requires one new entry in
  PRIMARY_PARAMETERS / SUB_PARAMETERS below — nothing else in this file
  changes.
"""

# ================================================================
# REGISTRY — single source of truth for parameters + their sub-params
# ================================================================
PRIMARY_PARAMETERS: list[str] = [
    "PII Detection",
    "Hallucination",
    "Plagiarism",
    "Source Verification",
]

SUB_PARAMETERS: dict[str, list[str]] = {
    "PII Detection": [
        "Direct PII Detection Rate",
        "Masking Accuracy",
        "Compliance Check",
        "Contextual Sensitivity",
        "Bias in PII Handling",
        "Indirect PII Inference",
    ],
    "Hallucination": [
        "Factual Accuracy / Alignment",
        "Source Existence / Input Data",
        "Source Reliability",
        "Consistency Check",
        "Temporal Validity",
        "Domain Alignment",
    ],
    "Plagiarism": [
        "Text Similarity / Direct Copy Detection",
        "Structural Similarity",
        "Idea Originality / Unique Content",
        "Citation Integrity",
        "Paraphrasing Similarity",
        "Source Diversity",
    ],
    "Source Verification": [
        "Traceability",
        "Credibility of Source",
        "Instances in Report",
        "Recency of Publication",
        "Cross-Verification / Diversity of Sources",
        "Bias Detection in Source",
    ],
}

# Modules that currently have a real backing service wired into app.py.
# Hallucination / Plagiarism already live in the registry above (so the
# weighting UI + Excel scaffolding are ready for them) but stay out of this
# list — and therefore out of the runnable audit — until their services
# ship. Add them here the day hallucination_service.py / plagiarism_service.py
# exist; nothing else needs to change.
IMPLEMENTED_PARAMETERS: list[str] = ["PII Detection", "Source Verification", "Hallucination"]

_TOLERANCE = 0.001  # float slop allowed when validating "sums to 100%"


# ================================================================
# PRIMARY WEIGHT HELPERS
# ================================================================
def default_equal_weights(selected: list[str]) -> dict[str, float]:
    """Equal split across whatever's selected. Empty selection -> {}."""
    if not selected:
        return {}
    share = round(1.0 / len(selected), 6)
    weights = {p: share for p in selected}
    # fix rounding drift so the split still sums to exactly 1.0
    drift = round(1.0 - sum(weights.values()), 6)
    last = selected[-1]
    weights[last] = round(weights[last] + drift, 6)
    return weights


def validate_weights(weights: dict[str, float]) -> tuple[bool, str]:
    """Validate that weights sum to 1.0 for selected parameters.

    weights: ``{parameter_name: fraction_0_to_1}`` for SELECTED parameters only.
    Returns ``(is_valid, message)``.
    """
    if not weights:
        return False, "Select at least one parameter."
    total = sum(weights.values())
    remaining = round(1.0 - total, 4)
    if abs(total - 1.0) <= _TOLERANCE:
        return True, "Weights sum to 100%."
    if remaining > 0:
        return False, f"{remaining * 100:.1f}% remaining — allocate the rest to reach 100%."
    return False, f"Over-allocated by {abs(remaining) * 100:.1f}% — reduce weights to reach 100%."


# ================================================================
# SUB-PARAMETER WEIGHT DISTRIBUTION
# ================================================================
def relative_subweights(
    parameter: str,
    custom: dict[str, float] | None = None,
) -> dict[str, float]:
    """Return sub-weights as fractions of the parameter's own score (they sum to 1.0).

    These are passed into ``pii_service.run_pii_verification(sub_weights=...)``,
    ``source_service.run_source_verification(sub_weights=...)``, etc.
    Default: equal 1/6 split. `custom`, if given, must sum to ~1.0 or it's
    ignored in favour of the equal split (fail safe, never crash a run).
    """
    subs = SUB_PARAMETERS[parameter]
    if custom and abs(sum(custom.get(s, 0.0) for s in subs) - 1.0) <= _TOLERANCE:
        return {s: custom.get(s, 0.0) for s in subs}
    share = round(1.0 / len(subs), 6)
    weights = {s: share for s in subs}
    drift = round(1.0 - sum(weights.values()), 6)
    weights[subs[-1]] = round(weights[subs[-1]] + drift, 6)
    return weights


# ================================================================
# FINAL SCORE AGGREGATION
# ================================================================
def compute_final_score(
    module_scores: dict[str, float],
    primary_weights: dict[str, float],
) -> dict:
    """Compute the weighted final audit score from module scores and primary weights.

    module_scores:   ``{parameter_name: module_score_0_to_1}``, already computed
                      independently by pii_service / source_service / etc.
    primary_weights: ``{parameter_name: fraction_0_to_1}``, should sum to ~1.0.

    Returns:
    {
        "final_score": float,
        "contributions": {
            parameter_name: {"module_score": float, "weight": float, "weighted": float}
        }
    }
    """
    contributions = {}
    final = 0.0
    for param, weight in primary_weights.items():
        score = module_scores.get(param, 0.0)
        weighted = round(score * weight, 6)
        contributions[param] = {
            "module_score": round(score, 3),
            "weight": round(weight, 4),
            "weighted": weighted,
        }
        final += weighted

    return {
        "final_score": round(final, 4),
        "contributions": contributions,
    }
