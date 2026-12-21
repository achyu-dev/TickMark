"""hallucination_service.py.

Wires the veritas/ TrustworthinessEngine into the main TickMark app.

veritas is now a proper Python sub-package (veritas/__init__.py exists and all
its internal imports have been prefixed with trust_pipeline.*), so it can be imported
directly alongside the main app's services/ without namespace clashes.

Returns the same result shape as pii_service and source_service so app.py's
render_sub_param_row() and compute_final_score() work unchanged.
"""

import streamlit as st

from services.weighting_service import relative_subweights
from trust_pipeline.models.document_type import DocumentType
from trust_pipeline.models.parser.document_metadata import DocumentMetadata
from trust_pipeline.models.parser.page import Page
from trust_pipeline.models.parser.parsed_document import ParsedDocument
from trust_pipeline.scoring.trustworthiness_engine import TrustworthinessEngine

_PARAMETER_NAME = "Hallucination"

# Map from weighting_service sub-param names → veritas evaluator keys
_SUB_TO_EVAL = {
    "Factual Accuracy / Alignment": "factual_accuracy",
    "Source Existence / Input Data": "source_existence",
    "Source Reliability": "source_reliability",
    "Consistency Check": "consistency",
    "Temporal Validity": "temporal_validity",
    "Domain Alignment": "domain_alignment",
}

_EVAL_KEYS = list(_SUB_TO_EVAL.values())


@st.cache_resource(show_spinner=False)
def _load_engine() -> TrustworthinessEngine:
    """Load once and cache — TrustworthinessEngine initialises heavy ML models."""
    return TrustworthinessEngine()


def _build_document(text: str) -> ParsedDocument:
    """Wrap plain text into a single-page ParsedDocument for the veritas pipeline."""
    return ParsedDocument(
        filename="input.pdf",
        document_type=DocumentType.PDF,
        metadata=DocumentMetadata(),
        pages=[Page(page_number=1, text=text, width=612.0, height=792.0)],
    )


def run_hallucination_check(
    text: str,
    sub_weights: dict | None = None,
) -> dict:
    """Run the veritas TrustworthinessEngine over `text`.

    Returns:
    {
        "score":           float,           # weighted overall hallucination score (0-1)
        "sub_scores":      [...],           # same shape as pii_service / source_service
        "summary":         dict,            # veritas engine summary stats
        "recommendations": list[str],       # veritas engine recommendations
    }
    """
    weights = sub_weights or relative_subweights(_PARAMETER_NAME)

    # Convert sub-param weights to veritas evaluator-key weights
    veritas_weights = {_SUB_TO_EVAL[sub]: w for sub, w in weights.items() if sub in _SUB_TO_EVAL}

    document = _build_document(text)
    engine = _load_engine()

    result = engine.evaluate(
        document=document,
        enabled=_EVAL_KEYS,
        weights=veritas_weights,
    )

    # Map ParameterScore objects back to the app's sub_scores format
    param_map = {p.name: p for p in result.parameters}
    sub_scores = []
    for sub_name, eval_key in _SUB_TO_EVAL.items():
        p = param_map.get(eval_key)
        score = round(p.score, 3) if p else 0.0
        sub_scores.append(
            {
                "sub_parameter": sub_name,
                "weight": weights.get(sub_name, round(1 / len(_SUB_TO_EVAL), 6)),
                "score": score,
                "reasoning": (
                    f"{eval_key.replace('_', ' ').title()} score: {score:.3f}. "
                    + (f"Normalized weight in engine: {p.normalized_weight:.3f}." if p else "")
                ),
            }
        )

    return {
        "score": result.final_score,
        "sub_scores": sub_scores,
        "summary": result.summary,
        "recommendations": result.recommendations,
    }
