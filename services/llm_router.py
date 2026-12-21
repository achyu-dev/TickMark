"""llm_router.py.

Thin shim: re-exports detect_pii and score_pii_context from whichever
LLM backend is selected via config.LLM_BACKEND ("openrouter" | "gemini").
All callers import from here so switching backends requires no other changes.
"""

from config import LLM_BACKEND

if LLM_BACKEND == "gemini":
    from services.gemini_service import detect_pii, score_pii_context
else:
    from services.openrouter_service import detect_pii, score_pii_context

__all__ = ["detect_pii", "score_pii_context"]
