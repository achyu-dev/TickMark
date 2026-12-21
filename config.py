"""Central configuration constants for the TickMark application."""

import os

# ── Model ──────────────────────────────────────────────────────────
GEMINI_MODEL = "gemini-2.5-flash"

# ── LLM backend ────────────────────────────────────────────────────
# "openrouter" uses OpenRouter API (default); "gemini" uses Gemini SDK directly.
# Set via LLM_BACKEND env var or override here.
LLM_BACKEND = os.getenv("LLM_BACKEND", "openrouter")

# ── Audit module weights (must sum to 1.0) ─────────────────────────
MODULE_WEIGHTS = {
    "pii": 0.25,
    "hallucination": 0.30,
    "sources": 0.25,
    "plagiarism": 0.20,
}

# ── Risk bands ─────────────────────────────────────────────────────
RISK_BANDS = {
    "trusted": (0.80, 1.00),
    "needs_review": (0.60, 0.80),
    "high_risk": (0.00, 0.60),
}

# ── Chunking defaults ──────────────────────────────────────────────
DEFAULT_CHUNK_SIZE = 2000
DEFAULT_CHUNK_OVERLAP = 200

# ── Presidio defaults ──────────────────────────────────────────────
DEFAULT_PRESIDIO_THRESHOLD = 0.5

# ── Scoring ────────────────────────────────────────────────────────
MAX_ENTITY_LENGTH = 120
MIN_ENTITY_LENGTH = 2


# Weights-------------
SOURCE_VERIFICATION_WEIGHTS = {
    "traceability": 0.20,
    "credibility": 0.25,
    "instances": 0.10,
    "recency": 0.20,
    "cross_verification": 0.15,
    "bias_detection": 0.10,
}
