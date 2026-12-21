"""pii_service.py.

PII Detection module for TickMark — scorecard version.

Sub-parameter weights are no longer hardcoded here. By default each of the
6 sub-parameters gets an equal 1/6 share (weighting_service.relative_subweights);
the app layer can instead pass in custom weights via `sub_weights`, driven
by the user-defined primary-parameter weighting system.

Two sub-scores are computed directly from the detected entities (no extra
API cost). The other four are judgment calls, batched into ONE OpenRouter
call via openrouter_service.score_pii_context.

Returns sub_scores in the same shape source_service.py uses
({"sub_parameter", "weight", "score", "reasoning"}), so app.py's existing
render_sub_param_row() works for PII with zero changes.
"""

from config import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, DEFAULT_PRESIDIO_THRESHOLD
from services.llm_router import detect_pii, score_pii_context
from services.post_processing import resolve_entities
from services.presidio_service import (
    deduplicate_entities,
    is_partially_masked,
    is_real_pii_value,
    merge_entities,
    presidio_detect,
    validate_entity,
)
from services.rag_service import get_relevant_context
from services.weighting_service import relative_subweights

_PARAMETER_NAME = "PII Detection"


# ================================================================
# TEXT CHUNKING
# ================================================================
def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> list:
    """Split text into overlapping chunks returning (start_offset, chunk_text) tuples."""
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append((start, text[start:end]))
        if end >= len(text):
            break
        start += chunk_size - overlap
    return chunks


# ================================================================
# ENTITY POSITION FIX-UP
# ================================================================
def recalculate_entity_positions(chunk: str, entities: list, global_offset: int) -> list:
    """Re-locate entity offsets from chunk-local to document-global positions.

    LLM-returned entities don't carry reliable character offsets. This function
    re-locates each entity's text within the chunk and converts to global
    (document-level) start/end indices, de-duping identical spans. Preserves
    the "source" tag (llm / regex_fallback) set by openrouter_service.
    """
    fixed, used_spans = [], set()
    for e in entities:
        entity_text = e.get("text", "").strip()
        if not entity_text:
            continue
        start_search = 0
        while True:
            local_start = chunk.find(entity_text, start_search)
            if local_start == -1:
                break
            local_end = local_start + len(entity_text)
            global_start = global_offset + local_start
            global_end = global_offset + local_end
            span_key = (global_start, global_end, entity_text, e.get("type"))
            if span_key not in used_spans:
                fixed.append(
                    {
                        "text": entity_text,
                        "type": e.get("type", "OTHER_ID"),
                        "startIndex": global_start,
                        "endIndex": global_end,
                        "isMasked": e.get("isMasked", is_partially_masked(entity_text)),
                        "source": e.get("source", "llm"),
                    }
                )
                used_spans.add(span_key)
            start_search = local_start + 1
    return fixed


# ================================================================
# HEURISTIC SUB-SCORES (computed, no API cost)
# ================================================================
def _direct_detection_rate_score(entities: list) -> tuple:
    """Score LLM detection rate versus regex fallback.

    A higher reliance on regex fallback means the primary detector
    under-performed on this document.
    """
    if not entities:
        return 1.0, "No entities present; detector had nothing to miss."
    llm_count = sum(1 for e in entities if e.get("source", "llm") == "llm")
    total = len(entities)
    score = round(llm_count / total, 3)
    reasoning = (
        f"{llm_count}/{total} entities were caught directly by the LLM detector; "
        f"the remainder needed the regex fallback."
    )
    return score, reasoning


def _masking_accuracy_score(entities: list, masked: list) -> tuple:
    """Proportion of detected PII that is properly masked/redacted."""
    if not entities:
        return 1.0, "No PII present to mask."
    score = round(len(masked) / len(entities), 3)
    reasoning = f"{len(masked)}/{len(entities)} detected PII entities are masked or redacted."
    return score, reasoning


# ================================================================
# MAIN ENTRY POINT
# ================================================================
def run_pii_verification(
    text: str,
    use_presidio: bool = True,
    score_threshold: float = DEFAULT_PRESIDIO_THRESHOLD,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
    use_compliance_context: bool = True,
    progress_callback: object = None,
    sub_weights: dict | None = None,
) -> dict:
    """Run full PII detection + scorecard scoring over `text`.

    sub_weights: optional {sub_parameter_name: fraction_0_to_1}, must sum to
    ~1.0. Defaults to an equal 1/6 split across the six sub-parameters
    (weighting_service.relative_subweights) when not supplied — this is
    what drives the "PII Detection = X%" -> equal-per-sub-parameter split
    from the sidebar's Scoring Weights section.

    progress_callback: optional fn(current_index, total_chunks) -> None.

    Returns:
    {
        "score": float,              # weighted overall PII module score (0-1)
        "sub_scores": [              # same shape as source_service sub_scores
            {"sub_parameter": str, "weight": float, "score": float, "reasoning": str},
            ...
        ],
        "entities": [...],
        "masked": [...],
        "unmasked": [...],
        "masked_findings": [...],
        "unmasked_findings": [...],
    }
    """
    weights = sub_weights or relative_subweights(_PARAMETER_NAME)

    # ---- 1. Entity extraction (chunked LLM + Presidio) ----
    all_entities = []
    chunks = chunk_text(text, chunk_size, overlap)

    for i, (offset, chunk) in enumerate(chunks):
        raw = detect_pii(chunk)
        fixed = recalculate_entity_positions(chunk, raw, offset)
        all_entities.extend(fixed)
        all_entities = deduplicate_entities(all_entities)
        if progress_callback:
            progress_callback(i + 1, len(chunks))

    entities_llm = deduplicate_entities(all_entities)
    entities_llm = resolve_entities(text, entities_llm)
    entities_llm = [e for e in entities_llm if validate_entity(e) and is_real_pii_value(e)]
    for e in entities_llm:
        e.setdefault("isMasked", is_partially_masked(e.get("text", "")))
        e.setdefault("source", "llm")

    if use_presidio:
        presidio_ents = presidio_detect(text, threshold=score_threshold)
        presidio_ents = [e for e in presidio_ents if validate_entity(e) and is_real_pii_value(e)]
        for e in presidio_ents:
            e.setdefault("source", "presidio")
        entities = merge_entities(entities_llm, presidio_ents)
    else:
        entities = sorted(entities_llm, key=lambda x: x["startIndex"])

    for e in entities:
        e.setdefault("isMasked", is_partially_masked(e.get("text", "")))
        e.setdefault("source", "llm")

    masked = [e for e in entities if e["isMasked"]]
    unmasked = [e for e in entities if not e["isMasked"]]

    # ---- 2. Heuristic sub-scores (no API cost) ----
    detection_score, detection_reasoning = _direct_detection_rate_score(entities)
    masking_score, masking_reasoning = _masking_accuracy_score(entities, masked)

    # ---- 3. Judgment-based sub-scores (1 batched OpenRouter call) ----
    compliance_context = get_relevant_context(text) if use_compliance_context else []
    context_scores = score_pii_context(text, entities, compliance_context)

    # ---- 4. Assemble sub_scores, weight pulled from the dynamic map ----
    sub_scores = [
        {
            "sub_parameter": "Direct PII Detection Rate",
            "weight": weights["Direct PII Detection Rate"],
            "score": detection_score,
            "reasoning": detection_reasoning,
        },
        {
            "sub_parameter": "Masking Accuracy",
            "weight": weights["Masking Accuracy"],
            "score": masking_score,
            "reasoning": masking_reasoning,
        },
        {
            "sub_parameter": "Compliance Check",
            "weight": weights["Compliance Check"],
            "score": context_scores["compliance"]["score"],
            "reasoning": context_scores["compliance"]["reasoning"],
        },
        {
            "sub_parameter": "Contextual Sensitivity",
            "weight": weights["Contextual Sensitivity"],
            "score": context_scores["contextual_sensitivity"]["score"],
            "reasoning": context_scores["contextual_sensitivity"]["reasoning"],
        },
        {
            "sub_parameter": "Bias in PII Handling",
            "weight": weights["Bias in PII Handling"],
            "score": context_scores["bias"]["score"],
            "reasoning": context_scores["bias"]["reasoning"],
        },
        {
            "sub_parameter": "Indirect PII Inference",
            "weight": weights["Indirect PII Inference"],
            "score": context_scores["indirect_inference"]["score"],
            "reasoning": context_scores["indirect_inference"]["reasoning"],
        },
    ]

    # ---- 5. Weighted overall module score ----
    total_weight = sum(s["weight"] for s in sub_scores)
    weighted_sum = sum(s["weight"] * s["score"] for s in sub_scores)
    overall_score = round(weighted_sum / total_weight, 3) if total_weight else 0.0

    # ---- 6. Flat findings for tables / Excel ----
    masked_findings = [
        {"Text": e["text"], "Type": e["type"], "Start": e["startIndex"], "End": e["endIndex"]} for e in masked
    ]
    unmasked_findings = [
        {"Text": e["text"], "Type": e["type"], "Start": e["startIndex"], "End": e["endIndex"]} for e in unmasked
    ]

    return {
        "score": overall_score,
        "sub_scores": sub_scores,
        "entities": entities,
        "masked": masked,
        "unmasked": unmasked,
        "masked_findings": masked_findings,
        "unmasked_findings": unmasked_findings,
    }
