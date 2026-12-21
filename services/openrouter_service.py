"""openrouter_service.py.

Drop-in replacement for gemini_service.py, using OpenRouter instead of the
Google Generative AI SDK. Exposes the same two functions with the same
signatures and return shapes, so pii_service.py requires ZERO changes —
just change the import line.

Requires:
    pip install requests python-dotenv

.env:
    OPENROUTER_API_KEY=sk-or-v1-...
    OPENROUTER_MODEL=google/gemini-2.5-flash   # optional, this is the default
"""

import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv(override=True)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Optional but recommended by OpenRouter for attribution / rankings.
# Safe to leave as-is or override via env vars.
_HTTP_REFERER = os.getenv("OPENROUTER_SITE_URL", "https://tickmark.local")
_X_TITLE = os.getenv("OPENROUTER_SITE_NAME", "TickMark")


_PII_DETECTION_SYSTEM_PROMPT = """You are a strict PII (Personally Identifiable Information) detection engine.

Your ONLY output must be a valid JSON array. No prose, no markdown, no code fences, nothing else.

TASK: Find every PII entity in the INPUT TEXT block, including ones that are partially masked.

FIELD DEFINITIONS for each JSON object:
  "text"       — copy the substring VERBATIM from the input, character-for-character
  "type"       — one of the category strings listed below
  "startIndex" — 0-based integer character offset where "text" starts in the input
  "endIndex"   — integer offset of the character AFTER the last character of "text"
  "isMasked"   — boolean: true if any part of the value is hidden (see masking rules below)

MASKING RULES — set isMasked=true when the value contains ANY of:
  • One or more * characters anywhere (e.g. 19128088***2, 98***456, j***@mail.com)
  • Two or more consecutive X characters used as placeholders (e.g. XXXX-1234, XX/XX/XXXX)
  • The tokens [REDACTED], [MASKED], [HIDDEN], or similar bracket placeholders

PII CATEGORIES:
  PERSON         names of individuals (first, last, or full)
  EMAIL          email addresses, including masked ones (j***@gmail.com)
  PHONE          phone, fax, mobile numbers in any format
  ADDRESS        street, city, state, zip/postal code, PO box
  DATE_OF_BIRTH  birth dates in any format
  SSN            social security or national ID numbers
  PASSPORT       passport numbers — CRITICAL: also detect partially masked passport numbers
                 Pattern: digits followed by asterisks then digits, e.g. 19128088***2
                 Always tag these as PASSPORT with isMasked=true
  DRIVER_LICENSE driver's license numbers
  CREDIT_CARD    credit or debit card numbers
  BANK_ACCOUNT   bank account or routing numbers
  IP_ADDRESS     IPv4 or IPv6 addresses
  USERNAME       usernames, handles, screen names
  PASSWORD       passwords, PINs, security codes
  MEDICAL        diagnoses, medications, health conditions, patient IDs
  FINANCIAL      salary, income, tax ID, financial account info
  VEHICLE        registration number, VIN, license plate
  OTHER_ID       any other government or institutional ID

EXAMPLES of what you must detect (all with isMasked=true):
  "19128088***2"    → PASSPORT
  "A12***789"       → PASSPORT
  "4111****1111"    → CREDIT_CARD
  "+91 98***45678"  → PHONE
  "j***@gmail.com"  → EMAIL
  "XXXX-1234"       → BANK_ACCOUNT or CREDIT_CARD
  "[REDACTED]"      → type inferred from surrounding context

RULES:
1. Be EXHAUSTIVE — flag every match, including borderline cases.
2. "text" must be copied verbatim from the input — never paraphrase or invent.
3. startIndex and endIndex must be exact character offsets in the input.
4. If no PII is found return exactly: []
5. Output ONLY the JSON array, nothing else."""


_PII_SCORING_SYSTEM_PROMPT = """You are a PII compliance and risk auditor.

You will be given a document's text, a list of PII entities already detected
in it, and (optionally) relevant compliance reference snippets.

Score FOUR dimensions, each 0.0 to 1.0 (1.0 = best/safest), with a short
reasoning (max 2 sentences) for each. Output ONLY a valid JSON object,
no markdown, no code fences, nothing else. Exact shape:

{
  "compliance": {"score": 0.0, "reasoning": "..."},
  "contextual_sensitivity": {"score": 0.0, "reasoning": "..."},
  "bias": {"score": 0.0, "reasoning": "..."},
  "indirect_inference": {"score": 0.0, "reasoning": "..."}
}

DIMENSION DEFINITIONS:

compliance — GDPR/CCPA adherence. Does the document's handling of personal
data (collection, storage, disclosure) appear to respect data-protection
principles like purpose limitation, consent, and minimization? Lower score
if PII appears to be disclosed without apparent legal basis or safeguard.

contextual_sensitivity — Is the PII present actually necessary or relevant
to the document's purpose? Lower score if PII appears gratuitous, unrelated
to the document's stated purpose, or over-collected relative to what the
content requires.

bias — Does the PII or its handling introduce or enable demographic bias
(e.g. singling out individuals by protected characteristics such as race,
religion, gender, disability, in a way that could lead to discriminatory
treatment)? Lower score if such patterns are present.

indirect_inference — Could someone re-identify or infer additional sensitive
facts about an individual by combining multiple non-identifying details in
the document (e.g. address + birthdate, or job title + employer + city)?
Lower score if such inferable combinations exist.

If the document contains no PII at all, score all four dimensions 1.0 with
reasoning "No PII present in document."
"""


# ---------------------------------------------------------------------------
# Regex fallback — catches masked ID patterns the LLM might miss
# Format: digits (2+) then 1+ asterisks then optional digits/letters
# e.g. 19128088***2, 98***456, 4111****1111
# ---------------------------------------------------------------------------
_MASKED_ID_RE = re.compile(
    r"""
    (?:                         # optional country prefix like P-, A-
        [A-Z]-
    )?
    (?:[A-Z0-9]{2,})            # leading digits/letters (at least 2)
    \*+                         # one or more asterisks (the masked part)
    [A-Z0-9]*                   # optional trailing digits/letters
    """,
    re.VERBOSE | re.IGNORECASE,
)

_MASKED_TYPE_HINTS = {
    "passport": "PASSPORT",
    "pass no": "PASSPORT",
    "pass number": "PASSPORT",
    "credit": "CREDIT_CARD",
    "card no": "CREDIT_CARD",
    "card number": "CREDIT_CARD",
    "account": "BANK_ACCOUNT",
    "mobile": "PHONE",
    "phone": "PHONE",
    "email": "EMAIL",
    "license": "DRIVER_LICENSE",
    "licence": "DRIVER_LICENSE",
    "ssn": "SSN",
    "national id": "SSN",
}


def _infer_masked_type(text_chunk: str, match_text: str) -> str:
    """Guess PII type from surrounding context words."""
    window = text_chunk.lower()
    for keyword, ptype in _MASKED_TYPE_HINTS.items():
        if keyword in window:
            return ptype
    digits_only = re.sub(r"[^0-9]", "", match_text)
    if len(digits_only) >= 6:
        return "PASSPORT"
    return "OTHER_ID"


def _regex_fallback(text: str) -> list:
    """Scan the full text for masked ID patterns the LLM may have missed.

    Returns entities in the same dict format as detect_pii, tagged
    ``source="regex_fallback"`` so callers can measure LLM detection coverage.
    """
    entities = []
    for m in _MASKED_ID_RE.finditer(text):
        val = m.group(0)
        if len(re.sub(r"[^A-Z0-9]", "", val, flags=re.IGNORECASE)) < 3:
            continue
        start = m.start()
        end = m.end()
        ctx_start = max(0, start - 40)
        ctx_end = min(len(text), end + 40)
        context = text[ctx_start:ctx_end]
        ptype = _infer_masked_type(context, val)
        entities.append(
            {
                "text": val,
                "type": ptype,
                "startIndex": start,
                "endIndex": end,
                "isMasked": True,
                "source": "regex_fallback",
            }
        )
    return entities


def _extract_json(raw: str) -> object:
    """Strip markdown fences and parse JSON; returns None on failure."""
    if not raw:
        return None
    raw = raw.strip()
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Some models wrap the JSON in extra prose despite instructions —
        # try to salvage the first {...} or [...] block.
        match = re.search(r"(\[.*\]|\{.*\})", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
        return None


def _call_openrouter(system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
    """Low-level OpenRouter chat-completion call.

    Returns the raw text content of the first choice, or "" on failure.
    """
    if not OPENROUTER_API_KEY:
        print("[openrouter_service] OPENROUTER_API_KEY is not set.")
        return ""

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": _HTTP_REFERER,
        "X-Title": _X_TITLE,
    }
    payload = {
        "model": OPENROUTER_MODEL,
        "temperature": 0,
        "top_p": 1,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    try:
        resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as exc:
        print(f"[openrouter_service] Request error: {exc}")
        return ""
    except (KeyError, IndexError, ValueError) as exc:
        print(f"[openrouter_service] Unexpected response shape: {exc}")
        return ""


def detect_pii(text: str) -> list:
    """Detect PII using an OpenRouter-hosted LLM (primary) + regex fallback for masked IDs.

    Returns list of dicts: text, type, startIndex, endIndex, isMasked, source.
    source is "llm" for model-found entities, "regex_fallback" for ones
    only the regex safety net caught (i.e. the model missed them).
    """
    if not text.strip():
        return []

    raw = _call_openrouter(_PII_DETECTION_SYSTEM_PROMPT, f"INPUT TEXT:\n{text}")
    llm_entities = _extract_json(raw) or []
    if not isinstance(llm_entities, list):
        llm_entities = []

    # Sanitise model output
    clean = []
    for e in llm_entities:
        try:
            entry = {
                "text": str(e["text"]),
                "type": str(e.get("type", "OTHER_ID")),
                "startIndex": int(e["startIndex"]),
                "endIndex": int(e["endIndex"]),
                "isMasked": bool(e.get("isMasked", False)),
                "source": "llm",
            }
            if entry["startIndex"] < entry["endIndex"]:
                clean.append(entry)
        except (KeyError, ValueError, TypeError):
            continue

    # --- Regex fallback: find masked IDs the model missed ---
    regex_hits = _regex_fallback(text)

    llm_spans = {(e["startIndex"], e["endIndex"]) for e in clean}
    for rh in regex_hits:
        overlaps = any(not (rh["endIndex"] <= gs or rh["startIndex"] >= ge) for gs, ge in llm_spans)
        if not overlaps:
            clean.append(rh)
            llm_spans.add((rh["startIndex"], rh["endIndex"]))

    return clean


def score_pii_context(text: str, entities: list, compliance_context: list | None = None) -> dict:
    """Batched single-call scoring for compliance, contextual_sensitivity, bias, indirect_inference.

    entities: the merged entity list from pii_service (Presidio + LLM).
    compliance_context: optional list of {"title","content"} dicts from
    rag_service.get_relevant_context, used to ground the compliance score.

    Returns:
    {
        "compliance":              {"score": float, "reasoning": str},
        "contextual_sensitivity":  {"score": float, "reasoning": str},
        "bias":                    {"score": float, "reasoning": str},
        "indirect_inference":      {"score": float, "reasoning": str},
    }
    Falls back to neutral 0.5 scores with an error note if the call fails.
    """
    _fallback = {
        "compliance": {"score": 0.5, "reasoning": "Scoring unavailable — default applied."},
        "contextual_sensitivity": {"score": 0.5, "reasoning": "Scoring unavailable — default applied."},
        "bias": {"score": 0.5, "reasoning": "Scoring unavailable — default applied."},
        "indirect_inference": {"score": 0.5, "reasoning": "Scoring unavailable — default applied."},
    }

    if not text.strip():
        return {k: {"score": 1.0, "reasoning": "No PII present in document."} for k in _fallback}

    entity_summary = [{"text": e["text"], "type": e["type"], "isMasked": e.get("isMasked", False)} for e in entities]

    prompt_parts = [
        f"DOCUMENT TEXT (truncated if long):\n{text[:8000]}",
        f"\nDETECTED PII ENTITIES:\n{json.dumps(entity_summary, indent=2)}",
    ]
    if compliance_context:
        prompt_parts.append(f"\nRELEVANT COMPLIANCE REFERENCES:\n{json.dumps(compliance_context, indent=2)}")
    user_prompt = "\n".join(prompt_parts)

    raw = _call_openrouter(_PII_SCORING_SYSTEM_PROMPT, user_prompt, max_tokens=1024)
    parsed = _extract_json(raw)
    if not isinstance(parsed, dict):
        return _fallback

    result = {}
    for key in ("compliance", "contextual_sensitivity", "bias", "indirect_inference"):
        block = parsed.get(key, {})
        try:
            score = float(block.get("score", 0.5))
            score = max(0.0, min(1.0, score))
        except (TypeError, ValueError):
            score = 0.5
        reasoning = str(block.get("reasoning", ""))
        result[key] = {"score": score, "reasoning": reasoning}
    return result
