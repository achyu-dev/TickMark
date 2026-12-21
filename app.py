"""TickMark Streamlit application entry point."""

import html
import io
import json

import pandas as pd
import streamlit as st
from bs4 import BeautifulSoup

from config import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, DEFAULT_PRESIDIO_THRESHOLD
from services.excel_service import build_audit_excel
from services.file_service import extract_text_from_file
from services.hallucination_service import run_hallucination_check
from services.pii_service import run_pii_verification
from services.rag_service import get_relevant_context
from services.source_service import run_source_verification
from services.weighting_service import (
    compute_final_score,
    default_equal_weights,
    relative_subweights,
    validate_weights,
)

# ================================================================
# PAGE CONFIG
# ================================================================
st.set_page_config(
    layout="wide",
    page_title="TickMark",
    page_icon="🖊️",
)

# ================================================================
# CUSTOM CSS
# ================================================================
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:ital,wght@0,300;0,400;0,500;1,300&family=Playfair+Display:wght@700;900&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [data-testid="stAppViewContainer"],
[data-testid="stMain"], [data-testid="stBottom"],
section.main, .stMainBlockContainer {
    background-color: #f0f4fa !important;
    color: #1a2240;
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stHeader"] { background: transparent; }

[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #d0daf0 !important;
}

[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"],
button[data-testid="stExpandSidebarButton"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    z-index: 99999 !important;
    background: white !important;
    background-color: white !important;
    border-radius: 6px !important;
    padding: 0.25rem !important;
    box-shadow: none !important;
    border: none !important;
}

[data-testid="stExpandSidebarButton"] span,
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"],
[data-testid="collapsedControl"] span,
[data-testid="stSidebarCollapsedControl"] span { color: #000000 !important; }

[data-testid="stSidebar"] button[kind="header"],
[data-testid="stSidebar"] button[kind="headerNoPadding"],
[data-testid="stSidebarContent"] button[kind="header"],
[data-testid="stSidebarContent"] button[kind="headerNoPadding"] {
    background: white !important;
    background-color: white !important;
    border: none !important;
    border-radius: 0 6px 6px 0 !important;
    box-shadow: none !important;
}

[data-testid="stSidebar"] button[kind="header"] span,
[data-testid="stSidebar"] button[kind="headerNoPadding"] span,
[data-testid="stSidebarContent"] button[kind="header"] span,
[data-testid="stSidebarContent"] button[kind="headerNoPadding"] span,
[data-testid="stSidebar"] button[kind="header"] [data-testid="stIconMaterial"],
[data-testid="stSidebar"] button[kind="headerNoPadding"] [data-testid="stIconMaterial"],
[data-testid="stSidebarContent"] button[kind="headerNoPadding"]
[data-testid="stIconMaterial"] { color: #000000 !important; }

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] > p {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.85rem;
    color: #5a6a8a;
}

[data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg { stroke: rgb(17 16 16 / 60%) !important; }

#MainMenu, footer { visibility: hidden; }

header[data-testid="stHeader"] {
    background: transparent !important;
    visibility: visible !important;
    display: block !important;
}

[data-testid="stDecoration"]      { display: none !important; }
[data-testid="stStatusWidget"]    { display: none !important; }
[data-testid="stMainMenuButton"]  { display: none !important; }
[data-testid="stAppDeployButton"] { display: none !important; }

.block-container { max-width: 1100px; padding: 2rem 2.5rem 4rem; }

.tickmark-header {
    display: flex;
    align-items: baseline;
    gap: 1rem;
    margin-bottom: 0.25rem;
    border-bottom: 2px solid #d0daf0;
    padding-bottom: 1.25rem;
}

.tickmark-logo {
    font-family: 'Playfair Display', serif;
    font-size: 3rem;
    font-weight: 900;
    color: #00338D;
    letter-spacing: -1px;
    line-height: 1;
}

.tickmark-tagline {
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    color: #7a8aaa;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    padding-bottom: 4px;
}

.section-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #7a8aaa;
    margin-bottom: 0.5rem;
    margin-top: 2rem;
}

.module-header {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 1rem 1.5rem;
    border-radius: 8px 8px 0 0;
    margin-bottom: 0;
    border: 1px solid #d0daf0;
    border-bottom: none;
}

.module-header-pii        { background: linear-gradient(135deg, #00338D 0%, #0057b8 100%); }
.module-header-source     { background: linear-gradient(135deg, #006644 0%, #00875a 100%); }
.module-header-hallucination { background: linear-gradient(135deg, #974F0C 0%, #C46A1F 100%); }
.module-header-plagiarism { background: linear-gradient(135deg, #483698 0%, #6554C0 100%); }

.module-header-title {
    font-family: 'Playfair Display', serif;
    font-size: 1.1rem;
    font-weight: 700;
    color: #ffffff;
}

.module-header-score {
    margin-left: auto;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    color: rgba(255,255,255,0.8);
    letter-spacing: 0.1em;
}

.module-body {
    background: #ffffff;
    border: 1px solid #d0daf0;
    border-radius: 0 0 8px 8px;
    padding: 1.5rem;
    margin-bottom: 2rem;
}

.metrics-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    margin: 1rem 0 1.5rem;
}

.metric-card {
    background: #f8faff;
    border: 1px solid #d0daf0;
    border-radius: 8px;
    padding: 1rem 1.25rem;
    position: relative;
    overflow: hidden;
}

.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
}

.metric-card.total::before    { background: #0091DA; }
.metric-card.masked::before   { background: #483698; }
.metric-card.unmasked::before { background: #00338D; }
.metric-card.source::before   { background: #00875a; }

.metric-value {
    font-family: 'Playfair Display', serif;
    font-size: 2.2rem;
    font-weight: 700;
    line-height: 1;
    margin-bottom: 0.3rem;
}

.metric-card.total    .metric-value { color: #0091DA; }
.metric-card.masked   .metric-value { color: #483698; }
.metric-card.unmasked .metric-value { color: #00338D; }
.metric-card.source   .metric-value { color: #00875a; }

.metric-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.62rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: #7a8aaa;
}

.sub-param-row {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0.75rem 1rem;
    border-radius: 6px;
    margin-bottom: 0.5rem;
    background: #f8faff;
    border: 1px solid #e8eef8;
}

.sub-param-name {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.85rem;
    font-weight: 500;
    color: #2a3a5a;
    min-width: 220px;
}

.sub-param-bar-wrap {
    flex: 1;
    background: #e8eef8;
    border-radius: 4px;
    height: 6px;
    overflow: hidden;
}

.sub-param-bar {
    height: 100%;
    border-radius: 4px;
    transition: width 0.4s ease;
}

.bar-high   { background: #00875a; }
.bar-medium { background: #F79233; }
.bar-low    { background: #DE350B; }

.sub-param-score {
    font-family: 'DM Mono', monospace;
    font-size: 0.75rem;
    font-weight: 500;
    min-width: 38px;
    text-align: right;
}

.score-high   { color: #00875a; }
.score-medium { color: #F79233; }
.score-low    { color: #DE350B; }

.sub-param-weight {
    font-family: 'DM Mono', monospace;
    font-size: 0.62rem;
    color: #9aaac0;
    min-width: 55px;
    text-align: right;
}

.reasoning-box {
    background: #f0f4fa;
    border-left: 3px solid #c0d0e8;
    border-radius: 0 6px 6px 0;
    padding: 0.6rem 0.9rem;
    margin-top: 0.3rem;
    font-size: 0.78rem;
    color: #5a6a8a;
    line-height: 1.6;
}

.highlight-panel {
    background: #ffffff;
    border: 1px solid #d0daf0;
    border-radius: 8px;
    padding: 1.5rem 1.75rem;
    line-height: 1.85;
    font-size: 0.92rem;
    color: #2a3a5a;
    font-family: 'DM Sans', sans-serif;
    margin-bottom: 1rem;
    max-height: 380px;
    overflow-y: auto;
}

.entity-masked {
    background-color: rgba(72, 54, 152, 0.10);
    color: #483698;
    border: 1px solid rgba(72, 54, 152, 0.30);
    padding: 1px 5px;
    border-radius: 4px;
    font-weight: 600;
}

.entity-unmasked {
    background-color: rgba(0, 145, 218, 0.10);
    color: #0073b0;
    border: 1px solid rgba(0, 145, 218, 0.30);
    padding: 1px 5px;
    border-radius: 4px;
    font-weight: 600;
}

.source-pill {
    display: inline-block;
    background: rgba(0, 134, 90, 0.08);
    border: 1px solid rgba(0, 134, 90, 0.25);
    color: #006644;
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    padding: 3px 9px;
    border-radius: 12px;
    margin: 3px 4px 3px 0;
}

.overall-score-banner {
    background: linear-gradient(135deg, #00338D 0%, #0057b8 100%);
    border-radius: 10px;
    padding: 1.5rem 2rem;
    display: flex;
    align-items: center;
    gap: 2rem;
    margin-bottom: 2rem;
}

.overall-score-num {
    font-family: 'Playfair Display', serif;
    font-size: 3.5rem;
    font-weight: 900;
    color: #ffffff;
    line-height: 1;
}

.overall-score-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: rgba(255,255,255,0.6);
    margin-bottom: 0.3rem;
}

.overall-score-verdict {
    font-family: 'DM Sans', sans-serif;
    font-size: 1.1rem;
    font-weight: 500;
    color: #ffffff;
}

.verdict-trustworthy  { color: #79F2C0; }
.verdict-review       { color: #FFE380; }
.verdict-reject       { color: #FF8F73; }

[data-testid="stButton"] > button {
    background: #00338D !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.72rem !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase !important;
    padding: 0.65rem 2rem !important;
}

[data-testid="stButton"] > button:hover { background: #0091DA !important; }

[data-testid="stDownloadButton"] > button {
    background: transparent !important;
    color: #00338D !important;
    border: 1px solid #b0c0e0 !important;
    border-radius: 4px !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.5rem !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase !important;
    padding: 0.3rem 1.0rem !important;
}

[data-testid="stFileUploader"],
[data-testid="stFileUploaderDropzone"],
[data-testid="stFileUploaderDropzoneInstructions"] {
    border: 1px dashed #4a5a7a !important;
    border-radius: 8px !important;
    padding: 0.5rem !important;
    background: #f0f4fa !important;
    color: #2a3a5a !important;
}

[data-testid="stFileUploader"] *     { color: #2a3a5a !important; background: transparent !important; }
[data-testid="stFileUploader"] small { color: #7a8aaa !important; }
[data-testid="stFileUploader"] button,
[data-testid="stFileUploader"] button *,
[data-testid="stFileUploader"] button span {
    background: #00338D !important;
    color: #ffffff !important;
}

[data-testid="stNumberInput"] input,
[data-testid="stNumberInput"] > div > div {
    background: #ffffff !important;
    color: #1a2240 !important;
    border-color: #c0d0e8 !important;
}

textarea {
    background: #ffffff !important;
    border: 1px solid #c0d0e8 !important;
    border-radius: 8px !important;
    color: #1a2240 !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.82rem !important;
    line-height: 1.6 !important;
}

[data-testid="stProgress"] > div > div { background: #0091DA !important; }

.compliance-card {
    background: #ffffff;
    border: 1px solid #d0daf0;
    border-left: 3px solid #0091DA;
    border-radius: 0 8px 8px 0;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    color: #2a3a5a;
    font-size: 0.85rem;
}

.no-result {
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    color: #9aaac0;
    letter-spacing: 0.1em;
    padding: 0.6rem 1rem;
    border: 1px dashed #c0d0e8;
    border-radius: 6px;
    display: inline-block;
}

.sidebar-section {
    font-family: 'DM Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #9aaac0;
    margin-bottom: 0.5rem;
    margin-top: 1.5rem;
    border-bottom: 1px solid #d0daf0;
    padding-bottom: 0.4rem;
}

.sidebar-logo {
    font-family: 'Playfair Display', serif;
    font-size: 1.1rem;
    font-weight: 900;
    color: #00338D;
    letter-spacing: -0.5px;
    margin-bottom: 0.15rem;
}

.sidebar-sub {
    font-family: 'DM Mono', monospace;
    font-size: 0.58rem;
    color: #9aaac0;
    letter-spacing: 0.15em;
    text-transform: uppercase;
}

.module-divider {
    border: none;
    border-top: 2px dashed #d0daf0;
    margin: 2rem 0;
}

.legend { display: flex; gap: 1.5rem; margin-bottom: 0.75rem; }
.legend-item {
    display: flex; align-items: center; gap: 0.4rem;
    font-family: 'DM Mono', monospace; font-size: 0.65rem;
    letter-spacing: 0.1em; text-transform: uppercase; color: #7a8aaa;
}
.legend-dot   { width: 10px; height: 10px; border-radius: 2px; }
.dot-masked   { background: rgba(72,54,152,0.25); border: 1px solid #483698; }
.dot-unmasked { background: rgba(0,145,218,0.20); border: 1px solid #0091DA; }

.weight-remaining-ok   { color: #00875a; font-family: 'DM Mono', monospace; font-size: 0.68rem; }
.weight-remaining-bad  { color: #DE350B; font-family: 'DM Mono', monospace; font-size: 0.68rem; }
</style>
""",
    unsafe_allow_html=True,
)

# ================================================================
# THEME
# ================================================================
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "⚙️ System"

_DARK_RULES = """
html, body, [data-testid="stAppViewContainer"],
[data-testid="stMain"], [data-testid="stBottom"],
section.main, .stMainBlockContainer {
    background-color: #0d1520 !important; color: #c8d8f0 !important;
}
[data-testid="stSidebar"] {
    background: #111827 !important; border-right: 1px solid #1e2d45 !important;
}
/* all sidebar labels, widget text, p tags */
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] > p { color: #c8d8f0 !important; }
.sidebar-section { color: #7a8aaa !important; border-bottom-color: #1e2d45 !important; }
.sidebar-sub, .tickmark-tagline, .section-label { color: #7a8aaa !important; }
.tickmark-header { border-bottom-color: #1e2d45 !important; }
/* inputs */
input, [data-testid="stNumberInput"] input,
[data-testid="stNumberInput"] > div > div {
    background: #1a2535 !important; color: #c8d8f0 !important;
    border-color: #2a3d5a !important;
}
textarea { background: #111827 !important; border-color: #1e2d45 !important; color: #c8d8f0 !important; }
/* file uploader */
[data-testid="stFileUploader"],
[data-testid="stFileUploaderDropzone"],
[data-testid="stFileUploaderDropzoneInstructions"] {
    background: #111827 !important; border-color: #2a3d5a !important;
}
[data-testid="stFileUploader"] * { color: #c8d8f0 !important; background: transparent !important; }
[data-testid="stFileUploader"] button,
[data-testid="stFileUploader"] button *,
[data-testid="stFileUploader"] button span {
    background: #00338D !important; color: #ffffff !important;
}
/* module cards */
.module-body { background: #111827 !important; border-color: #1e2d45 !important; }
.metric-card { background: #1a2535 !important; border-color: #1e2d45 !important; }
.sub-param-row { background: #1a2535 !important; border-color: #1e2d45 !important; }
.sub-param-name { color: #c8d8f0 !important; }
.sub-param-bar-wrap { background: #1e2d45 !important; }
.sub-param-weight { color: #7a8aaa !important; }
.reasoning-box {
    background: #1a2535 !important; border-left-color: #2a3d5a !important; color: #9aaac8 !important;
}
.highlight-panel, .compliance-card {
    background: #111827 !important; border-color: #1e2d45 !important; color: #c8d8f0 !important;
}
.no-result { color: #7a8aaa !important; border-color: #1e2d45 !important; }
.module-divider { border-top-color: #1e2d45 !important; }
.legend-item { color: #7a8aaa !important; }
/* sidebar collapse button */
[data-testid="stSidebar"] button[kind="header"],
[data-testid="stSidebar"] button[kind="headerNoPadding"],
[data-testid="stExpandSidebarButton"],
button[data-testid="stExpandSidebarButton"] {
    background: #111827 !important; background-color: #111827 !important;
}
[data-testid="stExpandSidebarButton"] span,
[data-testid="stSidebarCollapsedControl"] span { color: #c8d8f0 !important; }
"""

_DARK_CSS = f"<style>{_DARK_RULES}</style>"
_SYSTEM_CSS = f"<style>@media (prefers-color-scheme: dark) {{{_DARK_RULES}}}</style>"

_theme_val = st.session_state.get("theme_mode", "⚙️ System")
if _theme_val == "🌙 Dark":
    st.markdown(_DARK_CSS, unsafe_allow_html=True)
elif _theme_val == "⚙️ System":
    st.markdown(_SYSTEM_CSS, unsafe_allow_html=True)


# ================================================================
# HELPERS
# ================================================================
def remove_html_tags(text: str) -> str:
    """Strip HTML tags and return plain text."""
    return BeautifulSoup(text, "html.parser").get_text()


def clean_text(text: str) -> str:
    """Collapse whitespace and rejoin hyphenated line-breaks."""
    text = text.replace("-\n", "").replace("\n", " ")
    return " ".join(text.split()).strip()


def pii_findings_to_excel_bytes(masked_findings: list, unmasked_findings: list) -> bytes:
    """Serialize masked/unmasked PII findings to an in-memory Excel workbook."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_m = (
            pd.DataFrame(masked_findings) if masked_findings else pd.DataFrame(columns=["Text", "Type", "Start", "End"])
        )
        df_u = (
            pd.DataFrame(unmasked_findings)
            if unmasked_findings
            else pd.DataFrame(columns=["Text", "Type", "Start", "End"])
        )
        df_m.to_excel(writer, index=False, sheet_name="Masked Entities")
        df_u.to_excel(writer, index=False, sheet_name="Unmasked Entities")
    return buf.getvalue()


def score_color_class(score: float) -> str:
    """Return CSS class name based on score band."""
    if score >= 0.7:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def verdict_from_score(score: float) -> tuple[str, str, str]:
    """Return (label, CSS class, icon) for a trustworthiness score."""
    if score >= 0.8:
        return "Trustworthy", "verdict-trustworthy", "✓"
    if score >= 0.6:
        return "Needs Review", "verdict-review", "⚠"
    return "Reject", "verdict-reject", "✗"


def render_sub_param_row(sub: dict) -> None:
    """Render a single sub-parameter row with score bar and reasoning."""
    score = sub["score"]
    bar_class = f"bar-{score_color_class(score)}"
    sc_class = f"score-{score_color_class(score)}"
    bar_pct = int(score * 100)
    name = html.escape(sub["sub_parameter"])
    weight = sub["weight"]
    reasoning = html.escape(sub.get("reasoning", ""))

    st.markdown(
        f"""
    <div class="sub-param-row">
        <div class="sub-param-name">{name}</div>
        <div class="sub-param-bar-wrap">
            <div class="sub-param-bar {bar_class}" style="width:{bar_pct}%"></div>
        </div>
        <div class="sub-param-score {sc_class}">{score:.2f}</div>
        <div class="sub-param-weight">w={weight:.3f}</div>
    </div>
    <div class="reasoning-box">{reasoning}</div>
    """,
        unsafe_allow_html=True,
    )


# ================================================================
# SIDEBAR
# ================================================================
with st.sidebar:
    st.markdown(
        """
    <div class="sidebar-logo">TickMark</div>
    <div class="sidebar-sub">Document Intelligence · v1.0</div>
    """,
        unsafe_allow_html=True,
    )

    st.radio(
        "Theme",
        ["☀️", "🌙", "⚙️"],
        horizontal=True,
        label_visibility="collapsed",
        key="theme_mode",
    )

    st.markdown("---")

    # ── Module selection ────────────────────────────────────────
    st.markdown('<div class="sidebar-section">⬡ Audit Modules</div>', unsafe_allow_html=True)
    run_pii = st.checkbox("  PII Detection", value=True)
    run_source = st.checkbox("  Source Verification", value=True)
    run_halluc = st.checkbox("  Hallucination Check", value=False)
    run_plag = st.checkbox("  Plagiarism Detection", value=False, disabled=True, help="Coming soon")

    # Only modules with a real backing service can actually be selected —
    # Hallucination/Plagiarism stay in the weighting registry for when
    # hallucination_service.py / plagiarism_service.py ship, but their
    # checkboxes are disabled above so they never enter this list yet.
    selected_params = []
    if run_pii:
        selected_params.append("PII Detection")
    if run_source:
        selected_params.append("Source Verification")
    if run_halluc:
        selected_params.append("Hallucination")
    if run_plag:
        selected_params.append("Plagiarism")

    st.markdown("---")

    # ── Scoring weights ──────────────────────────────────────────
    st.markdown('<div class="sidebar-section">⬡ Scoring Weights</div>', unsafe_allow_html=True)

    primary_weights = {}
    weights_valid = False
    weight_msg = "Select at least one parameter."

    if selected_params:
        # Reset to an equal split whenever the SET of selected modules
        # changes — but leave the user's manual edits alone otherwise.
        sel_key = tuple(sorted(selected_params))
        if st.session_state.get("_weight_selection_key") != sel_key:
            eq = default_equal_weights(selected_params)
            for p in selected_params:
                st.session_state[f"weight_pct__{p}"] = round(eq[p] * 100, 2)
            st.session_state["_weight_selection_key"] = sel_key

        weight_pct = {}
        for p in selected_params:
            weight_pct[p] = st.number_input(
                f"{p} (%)",
                min_value=0.0,
                max_value=100.0,
                step=1.0,
                key=f"weight_pct__{p}",
            )

        primary_weights = {p: v / 100.0 for p, v in weight_pct.items()}
        weights_valid, weight_msg = validate_weights(primary_weights)

        remaining_cls = "weight-remaining-ok" if weights_valid else "weight-remaining-bad"
        icon = "✓" if weights_valid else "⚠"
        st.markdown(f'<div class="{remaining_cls}">{icon}  {weight_msg}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="no-result">Select a module above first</div>', unsafe_allow_html=True)

    st.markdown("---")

    # ── PII settings (only shown if PII selected) ───────────────
    if run_pii:
        st.markdown('<div class="sidebar-section">⬡ PII Settings</div>', unsafe_allow_html=True)
        use_presidio = st.toggle("Enable Presidio", value=True)
        use_rag = st.toggle("Show compliance context", value=True)
        score_threshold = st.slider("Presidio confidence", 0.1, 1.0, DEFAULT_PRESIDIO_THRESHOLD, 0.05)
        chunk_size = st.select_slider(
            "Chunk size (chars)", options=[2000, 3000, 5000, 8000, 10000], value=DEFAULT_CHUNK_SIZE
        )
        overlap = st.slider("Chunk overlap (chars)", 0, 1000, DEFAULT_CHUNK_OVERLAP, 50)
    else:
        use_presidio = True
        use_rag = False
        score_threshold = DEFAULT_PRESIDIO_THRESHOLD
        chunk_size = DEFAULT_CHUNK_SIZE
        overlap = DEFAULT_CHUNK_OVERLAP

    st.markdown("<br><br><br><br>", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="sidebar-section">⬡ About</div>', unsafe_allow_html=True)
    st.markdown(
        """
    <div style="font-family:'DM Mono',monospace;font-size:0.68rem;color:#9aaac0;line-height:1.7;">
        AI-powered document auditing pipeline.<br><br>
        Supports <strong style="color:#5a6a8a;">PDF, DOCX, TXT</strong>.
    </div>
    """,
        unsafe_allow_html=True,
    )


# ================================================================
# HEADER
# ================================================================
st.markdown(
    """
<div class="tickmark-header">
    <div class="tickmark-logo">TickMark</div>
    <div class="tickmark-tagline">Document Intelligence &amp; Compliance Audit</div>
    <div style="margin-left:auto;font-family:'DM Mono',monospace;font-size:0.62rem;
                color:#9aaac0;letter-spacing:0.15em;text-transform:uppercase;
                padding-bottom:4px;align-self:flex-end;">v1.0</div>
</div>
""",
    unsafe_allow_html=True,
)


# ================================================================
# INPUT
# ================================================================
col_upload, col_gap = st.columns([1, 2])
with col_upload:
    st.markdown('<div class="section-label">Upload document</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Upload file", type=["pdf", "docx", "txt"], label_visibility="collapsed")

raw_text = ""
if uploaded_file:
    raw_text = extract_text_from_file(uploaded_file.name, uploaded_file.read())

cleaned_text = clean_text(remove_html_tags(raw_text))

st.markdown('<div class="section-label">Or paste text directly</div>', unsafe_allow_html=True)
text_input = st.text_area(
    "Text input", value=cleaned_text, height=200, placeholder="Paste document text here…", label_visibility="collapsed"
)

if not selected_params:
    st.warning("⚠  Please select at least one audit module from the sidebar.")
elif not weights_valid:
    st.warning(f"⚠  {weight_msg}")

st.markdown("<br>", unsafe_allow_html=True)
analyze_clicked = st.button("⬡  Run Audit", type="primary")


# ================================================================
# ANALYSIS
# ================================================================
if analyze_clicked:
    if not text_input.strip():
        st.warning("⚠  Please enter some text before running the audit.")
        st.stop()

    if not selected_params:
        st.warning("⚠  Select at least one module in the sidebar.")
        st.stop()

    if not weights_valid:
        st.error(f"⚠  Fix the scoring weights in the sidebar before running the audit — {weight_msg}")
        st.stop()

    text_for_analysis = text_input[:30000]
    module_results = {}  # {parameter_name: result_dict} for every module that ran

    # ============================================================
    # MODULE 1 — PII DETECTION
    # ============================================================
    if run_pii:
        st.markdown('<hr class="module-divider">', unsafe_allow_html=True)
        pii_header_ph = st.empty()
        pii_header_ph.markdown(
            """
        <div class="module-header module-header-pii">
            <div class="module-header-title"> PII Detection</div>
            <div class="module-header-score">Running…</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        with st.container():
            progress = st.progress(0, text="Scanning for PII…")

            def _pii_progress(current: int, total: int) -> None:
                progress.progress(current / total, text=f"Chunk {current}/{total}…")

            pii_sub_weights = relative_subweights("PII Detection")
            pii_result = run_pii_verification(
                text_input,
                use_presidio=use_presidio,
                score_threshold=score_threshold,
                chunk_size=chunk_size,
                overlap=overlap,
                use_compliance_context=use_rag,
                progress_callback=_pii_progress,
                sub_weights=pii_sub_weights,
            )
            progress.empty()

            entities = pii_result["entities"]
            masked = pii_result["masked"]
            unmasked = pii_result["unmasked"]
            pii_score = pii_result["score"]
            module_results["PII Detection"] = pii_result

        pii_weight_pct = primary_weights.get("PII Detection", 0) * 100
        pii_header_ph.markdown(
            f"""
        <div class="module-header module-header-pii">
            <div class="module-header-title"> PII Detection</div>
            <div class="module-header-score">Score: {pii_score:.2f} · Weight: {pii_weight_pct:.0f}%</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        with st.container():
            st.markdown('<div class="module-body">', unsafe_allow_html=True)

            # Metrics
            st.markdown(
                f"""
            <div class="metrics-row">
                <div class="metric-card total">
                    <div class="metric-value">{len(entities)}</div>
                    <div class="metric-label">Total Entities</div>
                </div>
                <div class="metric-card masked">
                    <div class="metric-value">{len(masked)}</div>
                    <div class="metric-label">Masked</div>
                </div>
                <div class="metric-card unmasked">
                    <div class="metric-value">{len(unmasked)}</div>
                    <div class="metric-label">Unmasked (Live PII)</div>
                </div>
            </div>
            """,
                unsafe_allow_html=True,
            )

            # Findings export (no on-screen tables — download only)
            masked_findings = pii_result["masked_findings"]
            unmasked_findings = pii_result["unmasked_findings"]
            if masked_findings or unmasked_findings:
                dl_col1, dl_col2 = st.columns(2)
                with dl_col1:
                    st.download_button(
                        "↓ Findings (.xlsx)",
                        pii_findings_to_excel_bytes(masked_findings, unmasked_findings),
                        file_name="pii_findings.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                with dl_col2:
                    st.download_button(
                        "↓ Findings (.json)",
                        json.dumps(
                            {"masked": masked_findings, "unmasked": unmasked_findings},
                            indent=2,
                        ),
                        file_name="pii_findings.json",
                        mime="application/json",
                    )

            # Sub-parameter breakdown
            st.markdown('<div class="section-label">Sub-Parameter Breakdown</div>', unsafe_allow_html=True)
            for sub in pii_result["sub_scores"]:
                render_sub_param_row(sub)

            # RAG compliance
            if use_rag:
                st.markdown('<div class="section-label">Compliance Context</div>', unsafe_allow_html=True)
                context = get_relevant_context(text_input)
                if context:
                    for c in context:
                        st.markdown(
                            f"""
                        <div class="compliance-card">
                            <b>{html.escape(c["title"])}</b><br><br>
                            {html.escape(c["content"])}
                        </div>""",
                            unsafe_allow_html=True,
                        )
                else:
                    st.info("No compliance references found.")

            st.markdown("</div>", unsafe_allow_html=True)

    # ============================================================
    # MODULE 2 — SOURCE VERIFICATION
    # ============================================================
    if run_source:
        st.markdown('<hr class="module-divider">', unsafe_allow_html=True)

        with st.spinner("Running source verification…"):
            sv_sub_weights = relative_subweights("Source Verification")
            sv_result = run_source_verification(text_for_analysis, sub_weights=sv_sub_weights)

        sv_score = sv_result["score"]
        module_results["Source Verification"] = sv_result
        sc_cls = score_color_class(sv_score)
        sv_weight_pct = primary_weights.get("Source Verification", 0) * 100

        st.markdown(
            f"""
        <div class="module-header module-header-source">
            <div class="module-header-title"> Source Verification</div>
            <div class="module-header-score">Score: {sv_score:.2f} · Weight: {sv_weight_pct:.0f}%</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="module-body">', unsafe_allow_html=True)

        # Top metrics
        sources_found = sv_result.get("sources_found", [])
        details = sv_result.get("details", {})
        total_src = details.get("total_sources", len(sources_found))

        st.markdown(
            f"""
        <div class="metrics-row">
            <div class="metric-card source">
                <div class="metric-value">{sv_score:.2f}</div>
                <div class="metric-label">Parameter Score</div>
            </div>
            <div class="metric-card source">
                <div class="metric-value">{total_src}</div>
                <div class="metric-label">Sources Found</div>
            </div>
            <div class="metric-card source">
                <div class="metric-value">{len(sv_result["sub_scores"])}</div>
                <div class="metric-label">Sub-Parameters</div>
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # Sub-parameter breakdown
        st.markdown('<div class="section-label">Sub-Parameter Breakdown</div>', unsafe_allow_html=True)
        for sub in sv_result["sub_scores"]:
            render_sub_param_row(sub)

            # Extra details for bias indicators
            if sub["sub_parameter"] == "Bias Detection in Source":
                indicators = sub.get("bias_indicators", [])
                concerning = sub.get("most_concerning", "")
                if indicators:
                    st.markdown(
                        f'<div class="reasoning-box" style="margin-top:0;">'
                        f"<b>Indicators:</b> {html.escape(', '.join(indicators))}"
                        + (
                            f"<br><b>Most concerning:</b> {html.escape(concerning)}"
                            if concerning and concerning.lower() != "none"
                            else ""
                        )
                        + "</div>",
                        unsafe_allow_html=True,
                    )

            # Extra details for cross-verification
            if sub["sub_parameter"] == "Cross-Verification / Diversity of Sources":
                clusters = sub.get("independent_clusters", 0)
                st.markdown(
                    f'<div class="reasoning-box" style="margin-top:0;">'
                    f"<b>Independent clusters detected:</b> {clusters}</div>",
                    unsafe_allow_html=True,
                )

        # Sources list
        if sources_found:
            st.markdown('<div class="section-label">Extracted Sources</div>', unsafe_allow_html=True)
            pills = "".join(
                f'<span class="source-pill">{html.escape(s[:60])}{"…" if len(s) > 60 else ""}</span>'
                for s in sources_found
            )
            st.markdown(f'<div style="margin-bottom:1rem;">{pills}</div>', unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    # ============================================================
    # MODULE 3 — HALLUCINATION CHECK
    # ============================================================
    if run_halluc:
        st.markdown('<hr class="module-divider">', unsafe_allow_html=True)
        halluc_header_ph = st.empty()
        halluc_header_ph.markdown(
            """
        <div class="module-header module-header-hallucination">
            <div class="module-header-title"> Hallucination Check</div>
            <div class="module-header-score">Running…</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        with st.spinner("Running hallucination check (loading models on first run)…"):
            halluc_sub_weights = relative_subweights("Hallucination")
            halluc_result = run_hallucination_check(
                text_for_analysis,
                sub_weights=halluc_sub_weights,
            )

        halluc_score = halluc_result["score"]
        module_results["Hallucination"] = halluc_result
        halluc_weight_pct = primary_weights.get("Hallucination", 0) * 100

        halluc_header_ph.markdown(
            f"""
        <div class="module-header module-header-hallucination">
            <div class="module-header-title"> Hallucination Check</div>
            <div class="module-header-score">Score: {halluc_score:.2f} · Weight: {halluc_weight_pct:.0f}%</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="module-body">', unsafe_allow_html=True)

        summary = halluc_result.get("summary", {})
        st.markdown(
            f"""
        <div class="metrics-row">
            <div class="metric-card source">
                <div class="metric-value">{halluc_score:.2f}</div>
                <div class="metric-label">Parameter Score</div>
            </div>
            <div class="metric-card source">
                <div class="metric-value">{summary.get("evaluators_used", 6)}</div>
                <div class="metric-label">Evaluators Run</div>
            </div>
            <div class="metric-card source">
                <div class="metric-value">{round(summary.get("average_parameter_score", halluc_score), 2)}</div>
                <div class="metric-label">Avg Sub-Score</div>
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="section-label">Sub-Parameter Breakdown</div>', unsafe_allow_html=True)
        for sub in halluc_result["sub_scores"]:
            render_sub_param_row(sub)

        recommendations = halluc_result.get("recommendations", [])
        if recommendations:
            st.markdown('<div class="section-label">Recommendations</div>', unsafe_allow_html=True)
            for rec in recommendations:
                st.markdown(
                    f'<div class="reasoning-box">• {html.escape(rec)}</div>',
                    unsafe_allow_html=True,
                )

        st.markdown("</div>", unsafe_allow_html=True)

    # ============================================================
    # OVERALL SCORE BANNER
    # ============================================================
    if module_results:
        agg = compute_final_score(
            {p: r["score"] for p, r in module_results.items()},
            primary_weights,
        )
        overall = agg["final_score"]
        verdict, v_cls, v_icon = verdict_from_score(overall)

        modules_html = "".join(
            "<div style=\"font-family:'DM Mono',monospace;"
            'font-size:0.7rem;color:rgba(255,255,255,0.7);margin-bottom:0.25rem;">'
            f'{name}: <span style="color:#fff;font-weight:600;">{c["module_score"]:.2f}</span>'
            f' <span style="color:rgba(255,255,255,0.5);">× {c["weight"] * 100:.0f}%</span></div>'
            for name, c in agg["contributions"].items()
        )

        st.markdown('<hr class="module-divider">', unsafe_allow_html=True)
        st.markdown(
            f"""
        <div class="overall-score-banner">
            <div>
                <div class="overall-score-label">Overall Trustworthiness</div>
                <div class="overall-score-num">{overall}</div>
            </div>
            <div style="border-left:1px solid rgba(255,255,255,0.2);padding-left:2rem;">
                <div class="overall-score-verdict {v_cls}">{v_icon} {verdict}</div>
                <div style="font-family:'DM Mono',monospace;font-size:0.65rem;
                            color:rgba(255,255,255,0.5);margin-top:0.3rem;letter-spacing:0.1em;">
                    BASED ON {len(module_results)} MODULE(S) · USER-DEFINED WEIGHTS
                </div>
            </div>
            <div style="margin-left:auto;">{modules_html}</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        buf = io.BytesIO()
        build_audit_excel(module_results, primary_weights, buf)
        st.download_button(
            "↓ Export Audit Report (.xlsx)",
            data=buf.getvalue(),
            file_name="tickmark_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
