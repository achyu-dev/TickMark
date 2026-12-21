"""Post-processing utilities for LLM outputs."""

import re


def resolve_entities(text: str, entities: list) -> list:
    """Re-anchor each entity's startIndex/endIndex to the full document text.

    Key fixes vs previous version:
    - Uses re.escape() only for plain text; for masked values containing *
      we do a literal string search (str.find) to avoid regex misinterpretation.
    - Keeps ALL occurrences (including duplicates from chunk overlap) so the
      audit table shows every instance — deduplication is the UI's concern.
    - Does NOT use re.IGNORECASE for the span lookup so offsets are exact.
    """
    final = []

    for e in entities:
        val = e.get("text", "").strip()
        if not val:
            continue

        # -----------------------------------------------------------------
        # Choose lookup strategy based on whether the value is masked.
        # Masked values contain * which re.escape turns into \* — causing
        # finditer to match literal asterisks only (correct), but the real
        # problem is that Python regex \* is "zero or more of previous char"
        # without escaping context, so we just use plain string search for
        # anything that contains * to be safe.
        # -----------------------------------------------------------------
        if "*" in val or "[" in val:
            # Plain string search — safe for masked patterns like 19128088***2
            start = 0
            while True:
                idx = text.find(val, start)
                if idx == -1:
                    break
                new_e = e.copy()
                new_e["startIndex"] = idx
                new_e["endIndex"] = idx + len(val)
                final.append(new_e)
                start = idx + 1  # allow overlapping finds (duplicates wanted)
        else:
            # Regex search for plain text values
            try:
                pattern = re.escape(val)
                for m in re.finditer(pattern, text):
                    new_e = e.copy()
                    new_e["startIndex"] = m.start()
                    new_e["endIndex"] = m.end()
                    final.append(new_e)
            except re.error:
                # Fallback to plain search if regex still fails
                start = 0
                while True:
                    idx = text.find(val, start)
                    if idx == -1:
                        break
                    new_e = e.copy()
                    new_e["startIndex"] = idx
                    new_e["endIndex"] = idx + len(val)
                    final.append(new_e)
                    start = idx + 1

    return sorted(final, key=lambda x: x["startIndex"])
