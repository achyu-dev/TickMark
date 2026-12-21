"""Presidio NLP engine setup and PII analysis utilities."""

import os
import re
import sys

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_anonymizer import AnonymizerEngine

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import DEFAULT_PRESIDIO_THRESHOLD, MAX_ENTITY_LENGTH, MIN_ENTITY_LENGTH


# ── Engine singletons (expensive to init, so we do it once) ────────
def _build_analyzer() -> AnalyzerEngine:
    registry = RecognizerRegistry()
    registry.load_predefined_recognizers()

    # Optionally enhance with Azure Text Analytics when credentials are set
    try:
        from services.azure_presidio_recognizer import build_recognizer

        azure_rec = build_recognizer()
        if azure_rec is not None:
            registry.add_recognizer(azure_rec)
    except Exception as _az_err:
        print(f"[presidio_service] Azure recognizer skipped: {_az_err}")

    return AnalyzerEngine(registry=registry)


_analyzer = _build_analyzer()
_anonymizer = AnonymizerEngine()


def get_analyzer() -> AnalyzerEngine:
    """Return the singleton Presidio AnalyzerEngine instance."""
    return _analyzer


def get_anonymizer() -> AnonymizerEngine:
    """Return the singleton Presidio AnonymizerEngine instance."""
    return _anonymizer


def is_partially_masked(text: str) -> bool:
    """Return True if the text contains masking patterns like *** or XXXX."""
    if re.search(r"\*+", text):
        return True
    if re.search(r"X{2,}", text, re.IGNORECASE):
        return True
    return "[REDACTED]" in text.upper() or "[MASKED]" in text.upper()


def validate_entity(e: dict) -> bool:
    """Return True if the entity dict has non-empty text within the allowed length."""
    text = e.get("text", "").strip()
    if not text:
        return False
    return not len(text) > MAX_ENTITY_LENGTH


def is_real_pii_value(e: dict) -> bool:
    """Return True if the entity is unmasked and meets the minimum length threshold."""
    text = e.get("text", "").strip()
    return len(text) >= MIN_ENTITY_LENGTH and not is_partially_masked(text)


def presidio_detect(text: str, threshold: float = DEFAULT_PRESIDIO_THRESHOLD) -> list:
    """Run Presidio analysis on text and return a list of entity dicts."""
    results = _analyzer.analyze(text=text, language="en", score_threshold=threshold)
    entities = []
    for result in results:
        detected_text = text[result.start : result.end]
        entities.append(
            {
                "text": detected_text,
                "type": result.entity_type,
                "startIndex": result.start,
                "endIndex": result.end,
                "isMasked": is_partially_masked(detected_text),
            }
        )
    return entities


def deduplicate_entities(entities: list) -> list:
    """Remove overlapping or near-duplicate entities, keeping the longest span."""
    if not entities:
        return []
    entities = sorted(entities, key=lambda x: (x["startIndex"], -(x["endIndex"] - x["startIndex"])))
    final = []
    for current in entities:
        cs, ce, ct = current["startIndex"], current["endIndex"], current["text"].strip().lower()
        should_add = True
        for existing in final:
            es, ee, et = existing["startIndex"], existing["endIndex"], existing["text"].strip().lower()
            if ct == et and abs(cs - es) <= 2 and abs(ce - ee) <= 2:
                should_add = False
                break
            if not (ce <= es or cs >= ee):
                if (ce - cs) > (ee - es):
                    final.remove(existing)
                    final.append(current)
                should_add = False
                break
        if should_add:
            final.append(current)
    return sorted(final, key=lambda x: x["startIndex"])


def merge_entities(llm_entities: list, presidio_entities: list) -> list:
    """Merge Presidio entities into the LLM entity list, skipping exact duplicates."""
    # existing = set((e["startIndex"], e["endIndex"], e["text"]) for e in llm_entities)
    existing = {(e["startIndex"], e["endIndex"], e["text"]) for e in llm_entities}
    merged = llm_entities.copy()
    for e in presidio_entities:
        key = (e["startIndex"], e["endIndex"], e["text"])
        if key not in existing:
            merged.append(e)
    return sorted(merged, key=lambda x: x["startIndex"])
