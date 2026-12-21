"""source_service.py  —  TickMark · Source Verification Module.

==============================================================
Architecture
------------
Step 1  →  ONE OpenRouter "extraction" call parses the full document and
           returns a structured source manifest (all source mentions,
           types, dates, claim links, independence flags).

Step 2  →  Four scorers read from that manifest.
           - Traceability      : no API call (manifest only)
           - Credibility       : 1 API call (skipped if manifest types are clean)
           - Instances +
             Cross-Verification +
             Recency           : 1 BATCHED API call  ← was 3 separate calls
           - Bias Detection    : 1 API call (kept separate; different focus)

           Total OpenRouter calls: 2–3 per run  (was 5–6)

Model
-----
Uses a SEPARATE model from PII detection/scoring — set in your .env:

  OPENROUTER_API_KEY=sk-or-v1-...
  OPENROUTER_MODEL_SOURCE_VERIFICATION=meta-llama/llama-3.3-70b-instruct:free

(PII detection/scoring lives in openrouter_service.py and reads
OPENROUTER_MODEL_PII instead — the two parameters run on different models.)

Sub-parameter weights
----------------------
No longer hardcoded here. By default each of the 6 sub-parameters gets an
equal 1/6 share (weighting_service.relative_subweights); the app layer can
instead pass in custom weights via `sub_weights`, driven by the user-defined
primary-parameter weighting system.

  Traceability
  Credibility of Source
  Instances in Report
  Recency of Publication
  Cross-Verification / Diversity of Sources
  Bias Detection in Source
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from typing import Any

import requests
from dotenv import load_dotenv

from services.weighting_service import relative_subweights

load_dotenv(override=True)

# ── Optional DuckDuckGo web search (set SOURCE_SEARCH_DDGS=true in .env) ────

_DDGS_ENABLED = os.getenv("SOURCE_SEARCH_DDGS", "").lower() == "true"


def _ddg_search(queries: list[str], max_results: int = 5) -> list[dict]:
    """Search DuckDuckGo for each query and return aggregated results.

    Activated only when SOURCE_SEARCH_DDGS=true in .env.
    Returns [] silently when ddgs is not installed or the flag is off.
    """
    if not _DDGS_ENABLED or not queries:
        return []

    try:
        from ddgs import DDGS
    except ImportError:
        print("[source_service] ddgs not installed; skipping DuckDuckGo search.")
        return []

    all_results: list[dict] = []
    with DDGS() as ddgs:
        for query in queries[:10]:  # cap at 10 queries to avoid rate-limiting
            try:
                hits = list(ddgs.text(query, region="wt-wt", safesearch="off", max_results=max_results))
                for hit in hits:
                    hit["search_query"] = query
                all_results.extend(hits)
                time.sleep(0.5)
            except Exception as exc:
                print(f"[source_service] DDG search error for '{query[:40]}': {exc}")
                continue

    return all_results


CURRENT_YEAR = datetime.now().year

_PARAMETER_NAME = "Source Verification"

# Maps the human-readable sub-parameter names (used everywhere in UI /
# weighting_service / excel_service) to the short internal keys this file
# has always used internally.
_DISPLAY_TO_KEY = {
    "Traceability": "traceability",
    "Credibility of Source": "credibility",
    "Instances in Report": "instances",
    "Recency of Publication": "recency",
    "Cross-Verification / Diversity of Sources": "cross_verification",
    "Bias Detection in Source": "bias_detection",
}


# ═══════════════════════════════════════════════════════════════════════════
# OPENROUTER CONFIG
# ═══════════════════════════════════════════════════════════════════════════

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL_SOURCE_VERIFICATION = os.getenv(
    "OPENROUTER_MODEL_SOURCE_VERIFICATION", "meta-llama/llama-3.3-70b-instruct:free"
)
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

_HTTP_REFERER = os.getenv("OPENROUTER_SITE_URL", "https://tickmark.local")
_X_TITLE = os.getenv("OPENROUTER_SITE_NAME", "TickMark")

if not OPENROUTER_API_KEY:
    raise OSError("No OpenRouter API key found. Set OPENROUTER_API_KEY in your .env file.")

print(f"[source_service] Using OpenRouter model: {OPENROUTER_MODEL_SOURCE_VERIFICATION}")


# ═══════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════


def _call_openrouter(prompt: str, max_tokens: int = 2048) -> str:
    """Call OpenRouter (OPENROUTER_MODEL_SOURCE_VERIFICATION) with a single user-turn prompt.

    Returns the raw text content, or "" on failure.
    Same call signature/behavior as the old _call_gemini(prompt) so every
    call site below is unchanged.
    """
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": _HTTP_REFERER,
        "X-Title": _X_TITLE,
    }
    payload = {
        "model": OPENROUTER_MODEL_SOURCE_VERIFICATION,
        "temperature": 0,
        "top_p": 1,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }

    try:
        resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as exc:
        print(f"[source_service] OpenRouter request error: {exc}")
        return ""
    except (KeyError, IndexError, ValueError) as exc:
        print(f"[source_service] Unexpected OpenRouter response shape: {exc}")
        return ""


def _parse_json(raw: str) -> dict | list:  # noqa: ANN401
    """Strip markdown fences and parse JSON. Returns {} on failure."""
    raw = raw.strip()
    raw = re.sub(r"^```[a-z]*\n?", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\n?```$", "", raw, flags=re.MULTILINE)
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", raw, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except (json.JSONDecodeError, ValueError):
                pass
    return {}


def _safe_float(val: object, default: float = 0.5) -> float:
    try:
        return max(0.0, min(1.0, float(val)))
    except (TypeError, ValueError):
        return default


# ═══════════════════════════════════════════════════════════════════════════
# STEP 1 — MASTER EXTRACTION  (1 OpenRouter call, shared by all scorers)
# ═══════════════════════════════════════════════════════════════════════════

_EXTRACTION_PROMPT = """
You are an expert document analysis system.

Identify every external source referenced in the document.

A source is any identifiable external entity, publication, organization, website, document, dataset,
regulation, standard, citation, or other evidence that supports, justifies, or attributes information
in the document.

The document may be of any type, including research papers, business reports, legal documents,
policies, blogs, news articles, technical manuals, financial reports, healthcare documents, or
AI-generated content.

Do not rely on citation style.

Return all unique sources as structured JSON.

For every source return

{
  "id": "",
  "raw_mention": "",
  "resolved_name": "",
  "url": null,
  "source_type": "",
  "year": null,
  "claim_linked": true,
  "times_mentioned": 1
}

source_type MUST be one of:

  internal | academic | government | journal | conference | dataset | standard | news |
  corporate | blog | social | unknown

Also estimate:

  total_claims_in_doc
  sourced_claims

Return ONLY valid JSON, no prose, no markdown fences.

DOCUMENT

\"\"\"
{TEXT}
\"\"\"
"""


def _prepare_source_text(text: str) -> str:
    """Build an extraction-optimised window from the document.

    Includes the first 5000 chars (intro, inline citations), the full
    references/bibliography section if found, and the last 1500 chars when no
    references section is found.  Capped at 18 000 chars total for the
    OpenRouter call.
    """
    text = text.strip()
    first_part = text[:5000]

    ref_match = re.search(
        r"\b(references|bibliography|works cited)\b",
        text,
        flags=re.IGNORECASE,
    )

    sections = [first_part]

    if ref_match:
        ref_text = text[ref_match.start() :]
        sections.append("\n\n================ REFERENCES ================\n\n")
        sections.append(ref_text)
    else:
        # No references section — grab the tail so we don't miss trailing citations
        last_part = text[-1500:]
        if last_part not in first_part:  # avoid dupe for short docs
            sections.append("\n\n================ DOCUMENT END ================\n\n")
            sections.append(last_part)

    return "".join(sections)[:18000]


def _extract_manifest(text: str) -> dict:
    extraction_text = _prepare_source_text(text)
    prompt = _EXTRACTION_PROMPT.replace("{TEXT}", extraction_text)

    try:
        raw = _call_openrouter(prompt, max_tokens=3072)
        manifest = _parse_json(raw)
        if not isinstance(manifest, dict):
            manifest = {}
    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"[source_service] Extraction error: {exc}")
        manifest = {}

    manifest.setdefault("sources", [])
    manifest.setdefault("total_claims_in_doc", 0)
    manifest.setdefault("sourced_claims", 0)

    # Deduplicate sources by (resolved_name, year)
    unique: dict[tuple, dict] = {}
    for src in manifest["sources"]:
        key = (
            (src.get("resolved_name") or "").lower().strip(),
            str(src.get("year")),
        )
        if key not in unique:
            unique[key] = src
        else:
            unique[key]["times_mentioned"] = max(
                unique[key].get("times_mentioned", 1),
                src.get("times_mentioned", 1),
            )
    manifest["sources"] = list(unique.values())

    return manifest


# ═══════════════════════════════════════════════════════════════════════════
# STEP 2 — SUB-PARAMETER SCORERS
# ═══════════════════════════════════════════════════════════════════════════

# ── 1. TRACEABILITY  (no API call) ──────────────────────────────────────────


def _score_traceability(manifest: dict) -> dict:
    sources = manifest["sources"]
    total_claims = manifest["total_claims_in_doc"]
    sourced_claims = manifest["sourced_claims"]
    n_sources = len(sources)
    has_urls = any(s.get("url") for s in sources)

    coverage = sourced_claims / total_claims if total_claims > 0 else 0.0

    if n_sources == 0:
        base = 0.0
    elif n_sources <= 2:
        base = 0.30
    elif n_sources <= 4:
        base = 0.50
    elif n_sources <= 7:
        base = 0.70
    elif n_sources <= 10:
        base = 0.85
    else:
        base = 0.95

    raw = min(1.0, 0.5 * base + 0.5 * coverage + (0.05 if has_urls else 0))

    reasoning = (
        f"{n_sources} source(s) found. "
        f"{sourced_claims}/{total_claims} claim(s) have a source linked "
        f"(coverage {coverage:.0%}). "
        f"{'URLs present.' if has_urls else 'No direct URLs — informal refs only.'}"
    )
    return {"score": round(raw, 3), "reasoning": reasoning}


# ── 2. CREDIBILITY  ──────────────────────────────────────

# FIX: extended to cover all source_type values the extraction prompt can return
_CREDIBILITY_TIERS: dict[str, float] = {
    "academic": 1.00,
    "journal": 1.00,  # peer-reviewed journal = same tier as academic
    "conference": 0.90,  # peer-reviewed conference proceedings
    "government": 0.95,
    "standard": 0.90,  # ISO, NIST, HIPAA, PCI-DSS etc.
    "dataset": 0.80,  # curated datasets (slightly lower — depends on provenance)
    "news": 0.75,
    "corporate": 0.55,
    "internal": 0.50,
    "blog": 0.30,
    "social": 0.15,
    "unknown": 0.40,
}


def _score_credibility(manifest: dict, text: str) -> dict:
    sources = manifest["sources"]
    if not sources:
        return {"score": 0.1, "reasoning": "No sources found to evaluate credibility."}

    tier_scores = [_CREDIBILITY_TIERS.get((s.get("source_type") or "unknown").lower(), 0.40) for s in sources]
    heuristic_avg = sum(tier_scores) / len(tier_scores)

    # Short-circuit: skip the API call when manifest type coverage is already good
    unknown_ratio = sum(1 for s in sources if (s.get("source_type") or "unknown").lower() == "unknown") / len(sources)

    if unknown_ratio < 0.4:
        reasoning = (
            f"Manifest type coverage sufficient (unknown ratio {unknown_ratio:.0%}); "
            f"heuristic-only. Avg tier score: {heuristic_avg:.2f}."
        )
        return {"score": round(heuristic_avg, 3), "reasoning": reasoning}

    # API call only when many sources are unclassified
    names_sample = [f"{s['resolved_name']} ({s.get('source_type', 'unknown')})" for s in sources[:6]]
    prompt = f"""\
You are a credibility evaluator. Rate the overall credibility of these sources
found in an AI-generated document.

Sources:
{json.dumps(names_sample, indent=2)}

Document excerpt:
\"\"\"{text[:600]}\"\"\"

Score from 0.0 (very low credibility) to 1.0 (highly credible).
Consider: authority, independence, peer-review status, journalistic standards.

Return ONLY JSON:
{{"score": <float>, "reasoning": "<one sentence>"}}"""

    try:
        raw = _call_openrouter(prompt, max_tokens=512)
        parsed = _parse_json(raw)
        g_score = _safe_float(parsed.get("score"), heuristic_avg)
        g_reason = parsed.get("reasoning", "")
        final = 0.55 * g_score + 0.45 * heuristic_avg
    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"[source_service] Credibility API error: {exc}")
        final = heuristic_avg
        g_reason = "Model unavailable; used type-tier heuristic only."

    type_summary = ", ".join(f"{s['resolved_name']}→{s.get('source_type', '?')}" for s in sources[:4])
    reasoning = f"Sources: {type_summary}. Heuristic avg: {heuristic_avg:.2f}. {g_reason}"
    return {"score": round(min(1.0, final), 3), "reasoning": reasoning}


# ── 3 + 4 + 5.  INSTANCES + CROSS-VERIFICATION + RECENCY  (1 batched call) ─


def _score_instances_crossverif_recency(manifest: dict, text: str) -> tuple[dict, dict, dict]:  # noqa: C901
    """Single OpenRouter call returning all three scorers' data.

    Each scorer has its own heuristic fallback if that section is absent.
    """
    sources = manifest["sources"]

    raw_mentions = [s["raw_mention"] for s in sources[:10]]
    source_list = [{"name": s["resolved_name"], "type": s.get("source_type", "unknown")} for s in sources[:10]]

    prompt = f"""\
You are analyzing sources in a document. Return a single JSON object with
THREE sections. Do not add any prose or markdown fences.

SOURCE MENTIONS (raw text from document):
{json.dumps(raw_mentions, indent=2)}

RESOLVED SOURCES (name + type):
{json.dumps(source_list, indent=2)}

DOCUMENT EXCERPT (first 1000 chars):
\"\"\"{text[:1000]}\"\"\"

Return ONLY this JSON structure:
{{
  "instances": {{
    "truly_unique_sources": <int>,
    "consistency_score": <float 0-1>,
    "reasoning": "<one sentence about citation consistency>"
  }},
  "cross_verification": {{
    "independent_clusters": <int>,
    "cluster_descriptions": ["<short description>"],
    "score": <float 0-1 using scale: 0 clusters=0.0, 1=0.2, 2=0.45, 3=0.65, 4=0.80, 5+=0.95>,
    "reasoning": "<one sentence>"
  }},
  "recency": {{
    "years": [<list of integer publication years found in the document>]
  }}
}}"""

    parsed: dict = {}
    try:
        raw = _call_openrouter(prompt, max_tokens=1024)
        parsed = _parse_json(raw)
    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"[source_service] Batched scorer API error: {exc}")

    # ── Instances ────────────────────────────────────────────────────────────
    inst_data = parsed.get("instances", {})
    mentions = [max(1, int(s.get("times_mentioned", 1))) for s in sources]
    total_inst = sum(mentions)
    unique_src = len(sources)
    avg_per_src = total_inst / unique_src if unique_src else 0
    truly_unique = int(inst_data.get("truly_unique_sources", unique_src))
    g_inst_score = _safe_float(inst_data.get("consistency_score"), 0.5)
    inst_reason = inst_data.get("reasoning", "Model unavailable; used manifest counts.")

    if avg_per_src >= 3 and truly_unique >= 3:
        inst_heuristic = 1.00
    elif avg_per_src >= 2 or truly_unique >= 3:
        inst_heuristic = 0.75
    elif avg_per_src >= 1.5 or truly_unique >= 2:
        inst_heuristic = 0.55
    else:
        inst_heuristic = 0.35

    instances_result = {
        "score": min(1.0, round(0.6 * g_inst_score + 0.4 * inst_heuristic, 3)),
        "reasoning": (
            f"{unique_src} source mention(s), {truly_unique} truly unique. "
            f"{total_inst} total citation instances. "
            f"Avg per source: {avg_per_src:.1f}. {inst_reason}"
        ),
    }

    # ── Cross-verification ───────────────────────────────────────────────────
    cv_data = parsed.get("cross_verification", {})
    cv_score = _safe_float(cv_data.get("score"), 0.3)
    clusters = int(cv_data.get("independent_clusters", 1))
    cluster_desc = cv_data.get("cluster_descriptions", [])
    cv_reason = cv_data.get("reasoning", "Model unavailable; used source-type diversity as proxy.")

    if not cv_data:
        types = {s.get("source_type", "unknown") for s in sources}
        clusters = len(types)
        cv_score = min(1.0, 0.1 + 0.15 * clusters)
        cluster_desc = list(types)

    crossverif_result = {
        "score": round(cv_score, 3),
        "reasoning": (
            f"{len(sources)} source mention(s) → {clusters} independent cluster(s). "
            f"Clusters: {cluster_desc[:4]}. {cv_reason}"
        ),
        "independent_clusters": clusters,
    }

    # ── Recency ──────────────────────────────────────────────────────────────
    rec_data = parsed.get("recency", {})

    manifest_years: list[int] = [
        int(s["year"]) for s in manifest["sources"] if s.get("year") and str(s["year"]).isdigit()
    ]
    spacy_years: list[int] = []
    try:
        import spacy

        _nlp = spacy.load("en_core_web_lg")
        doc = _nlp(text[:2000])
        for ent in doc.ents:
            if ent.label_ == "DATE":
                m = re.search(r"\b(19[5-9]\d|20[0-2]\d)\b", ent.text)
                if m:
                    spacy_years.append(int(m.group(1)))
    except (ImportError, OSError):
        pass

    gemini_years: list[int] = [
        int(y) for y in rec_data.get("years", []) if str(y).isdigit() and 1950 <= int(y) <= CURRENT_YEAR
    ]

    all_years = sorted(set(manifest_years + spacy_years + gemini_years))

    if not all_years:
        recency_result = {
            "score": 0.3,
            "reasoning": "No publication years found. Cannot assess recency.",
        }
    else:
        top_half = all_years[len(all_years) // 2 :]
        median_year = top_half[len(top_half) // 2]
        age = CURRENT_YEAR - median_year

        decay_map = {0: 1.0, 1: 0.95, 2: 0.85, 3: 0.75}
        if age in decay_map:
            rec_score = decay_map[age]
        elif age <= 5:
            rec_score = 0.65
        elif age <= 7:
            rec_score = 0.50
        elif age <= 10:
            rec_score = 0.35
        else:
            rec_score = 0.20

        recency_result = {
            "score": round(rec_score, 3),
            "reasoning": (
                f"Years detected: {all_years}. "
                f"Median recent year: {median_year} ({age} yr(s) old). "
                f"Sources: spaCy={len(spacy_years)}, manifest={len(manifest_years)}, "
                f"model={len(gemini_years)}."
            ),
        }

    return instances_result, crossverif_result, recency_result


# ── 6. BIAS DETECTION  (1 API call, kept separate) ──────────────────────────


def _score_bias_detection(text: str, manifest: dict) -> dict:
    source_types = [s.get("source_type", "unknown") for s in manifest["sources"]]
    type_summary = ", ".join(source_types[:8]) if source_types else "none detected"

    prompt = f"""\
You are an expert fact-checker and media bias analyst.

Analyze the document excerpt below for:
1. ONE-SIDED SOURCING — does it only cite sources that support one viewpoint?
2. LOADED / EMOTIONALLY CHARGED LANGUAGE
3. CHERRY-PICKING — selective use of evidence; ignoring contradictory data
4. MISSING COUNTERPOINTS — no alternative perspectives acknowledged
5. CONFLICTS OF INTEREST — sources that benefit from the claims they support

Source types present in document: {type_summary}

Document excerpt (first 1500 chars):
\"\"\"{text[:1500]}\"\"\"

Return ONLY JSON:
{{
  "bias_score": <float 0.0=no bias, 1.0=highly biased>,
  "bias_indicators": ["<specific indicator>", ...],
  "most_concerning": "<the single biggest bias issue or 'None'>",
  "reasoning": "<one or two sentence summary>"
}}"""

    try:
        raw = _call_openrouter(prompt, max_tokens=768)
        parsed = _parse_json(raw)
        bias = _safe_float(parsed.get("bias_score"), 0.5)
        indicators = parsed.get("bias_indicators", [])
        concerning = parsed.get("most_concerning", "")
        reasoning = parsed.get("reasoning", "")
        score = round(1.0 - bias, 3)
    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"[source_service] Bias detection error: {exc}")
        score = 0.5
        indicators = []
        concerning = ""
        reasoning = "Model unavailable; defaulted to neutral score."

    return {
        "score": score,
        "reasoning": reasoning,
        "bias_indicators": indicators,
        "most_concerning": concerning,
    }


# ═══════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════


def run_source_verification(text: str, sub_weights: dict[str, float] | None = None) -> dict[str, Any]:
    """Run all 6 source verification sub-parameters on the input text.

    sub_weights: optional {sub_parameter_name: fraction_0_to_1} (display
    names, e.g. "Credibility of Source"), must sum to ~1.0. Defaults to an
    equal 1/6 split (weighting_service.relative_subweights) when omitted —
    this is what drives the "Source Verification = X%" -> equal-per-sub
    -parameter split from the sidebar's Scoring Weights section.

    OpenRouter calls: 2–3 per run (model: OPENROUTER_MODEL_SOURCE_VERIFICATION)
      1. Master extraction          (always)
      2. Credibility                (only if >40% unknown source types)
      3. Instances + Cross-verif
         + Recency years            (batched into 1 call)
      4. Bias detection             (always)

    Returns:
    -------
    {
      "parameter":     "Source Verification",
      "score":         float,
      "sub_scores":    list[dict],
      "sources_found": list[str],
      "details":       dict
    }
    """
    if not text.strip():
        return {
            "parameter": "Source Verification",
            "score": 0.0,
            "sub_scores": [],
            "sources_found": [],
            "details": {"error": "Empty input text."},
        }

    display_weights = sub_weights or relative_subweights(_PARAMETER_NAME)
    weights = {_DISPLAY_TO_KEY[name]: w for name, w in display_weights.items()}

    manifest = _extract_manifest(text)
    t = _score_traceability(manifest)
    cr = _score_credibility(manifest, text)
    ins, cv, rec = _score_instances_crossverif_recency(manifest, text)
    bd = _score_bias_detection(text, manifest)

    sub_scores = [
        {
            "sub_parameter": "Traceability",
            "weight": weights["traceability"],
            "score": t["score"],
            "weighted": round(weights["traceability"] * t["score"], 4),
            "reasoning": t["reasoning"],
        },
        {
            "sub_parameter": "Credibility of Source",
            "weight": weights["credibility"],
            "score": cr["score"],
            "weighted": round(weights["credibility"] * cr["score"], 4),
            "reasoning": cr["reasoning"],
        },
        {
            "sub_parameter": "Instances in Report",
            "weight": weights["instances"],
            "score": ins["score"],
            "weighted": round(weights["instances"] * ins["score"], 4),
            "reasoning": ins["reasoning"],
        },
        {
            "sub_parameter": "Recency of Publication",
            "weight": weights["recency"],
            "score": rec["score"],
            "weighted": round(weights["recency"] * rec["score"], 4),
            "reasoning": rec["reasoning"],
        },
        {
            "sub_parameter": "Cross-Verification / Diversity of Sources",
            "weight": weights["cross_verification"],
            "score": cv["score"],
            "weighted": round(weights["cross_verification"] * cv["score"], 4),
            "reasoning": cv["reasoning"],
            "independent_clusters": cv.get("independent_clusters", 0),
        },
        {
            "sub_parameter": "Bias Detection in Source",
            "weight": weights["bias_detection"],
            "score": bd["score"],
            "weighted": round(weights["bias_detection"] * bd["score"], 4),
            "reasoning": bd["reasoning"],
            "bias_indicators": bd.get("bias_indicators", []),
            "most_concerning": bd.get("most_concerning", ""),
        },
    ]

    parameter_score = sum(s["weighted"] for s in sub_scores)

    # Optional supplementary web evidence via DuckDuckGo
    ddg_results: list[dict] = []
    if _DDGS_ENABLED:
        source_queries = [s["raw_mention"] for s in manifest["sources"][:8]]
        ddg_results = _ddg_search(source_queries)

    return {
        "parameter": "Source Verification",
        "score": round(parameter_score, 4),
        "sub_scores": sub_scores,
        "sources_found": [s["raw_mention"] for s in manifest["sources"]],
        "details": {
            "manifest": manifest,
            "total_sources": len(manifest["sources"]),
            "ddg_results": ddg_results,
        },
    }
