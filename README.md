# TickMark

An AI-powered document auditing platform that evaluates uploaded reports across multiple trust dimensions and produces a final **Trustworthiness Score** with per-module breakdowns, exportable as Excel reports.

Built with Streamlit, Microsoft Presidio, Google Gemini / OpenRouter LLMs, and a local hallucination detection engine (VeritasAI).

---

## Features

| Module | Status | Description |
|---|---|---|
| 🔏 PII Detection | ✅ Active | Dual LLM + Presidio NLP detection across 6 sub-parameters |
| 🔗 Source Verification | ✅ Active | LLM-based citation credibility, recency, and bias scoring |
| 🧠 Hallucination Check | ✅ Active | Local ML engine (FAISS + NLI) with 6 factual evaluators |
| 📋 Plagiarism Detection | 🚧 Scaffolded | Architecture in place; scoring engine not yet implemented |

---

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (recommended) or pip

### Install

```bash
# With uv (recommended) — installs all deps including the spaCy model
uv sync

# Or with pip
pip install -r requirements.txt
```

### Configure

```bash
cp .env.example .env
```

Fill in your API keys — all variables are documented in `.env.example`.

### Run

```bash
# With uv
uv run streamlit run app.py

# Or with pip (activate venv first)
streamlit run app.py
```

---

## Architecture

```
app.py                          ← Streamlit UI + module orchestration
│
├── services/
│   ├── file_service.py         ← Document text extraction (PyPDF2 / Azure ADI)
│   ├── pii_service.py          ← PII detection (LLM + Presidio)
│   ├── presidio_service.py     ← Presidio engine (spaCy + optional Azure TA)
│   ├── source_service.py       ← Source verification (OpenRouter + optional DDG)
│   ├── hallucination_service.py← Wraps trust_pipeline
│   ├── weighting_service.py    ← Central scoring & weight normalization
│   ├── excel_service.py        ← Multi-sheet Excel report builder
│   ├── llm_router.py           ← Gemini / OpenRouter backend switcher
│   ├── gemini_service.py       ← Gemini PII backend
│   ├── openrouter_service.py   ← OpenRouter PII backend
│   ├── adi_parser.py           ← Azure Document Intelligence PDF parser
│   ├── azure_presidio_recognizer.py ← Azure Text Analytics → Presidio bridge
│   └── rag_service.py          ← RAG compliance context (knowledge base)
│
├── trust_pipeline/             ← VeritasAI hallucination engine
│   ├── evaluators/             ← 6 factual evaluators (FAISS + NLI)
│   ├── extractors/             ← Claim, reference, URL extractors
│   ├── models/                 ← Pydantic data models
│   ├── parsers/                ← PDF parser (pdfminer)
│   └── scoring/                ← TrustworthinessEngine orchestrator
│
├── prompts/                    ← LLM prompt templates
└── config.py                   ← Central configuration constants
```

---

## Audit Modules

### 🔏 PII Detection

Detects 20 entity types (PERSON, EMAIL_ADDRESS, PHONE_NUMBER, CREDIT_CARD, US_SSN, etc.) using a dual-engine approach:

1. **LLM pass** — Gemini or OpenRouter flags sensitive entities with contextual reasoning
2. **Presidio pass** — spaCy-backed NLP detection with optional Azure Text Analytics enhancement

Sub-parameters: Direct PII Detection Rate · Masking Accuracy · Compliance Check · Contextual Sensitivity · Bias in PII Handling · Indirect PII Inference

### 🔗 Source Verification

Three OpenRouter calls per run:

1. **Extraction** — builds a source manifest (type, URL, date, claim linkage)
2. **Credibility + Batch** — scores traceability, recency, cross-verification, instances
3. **Bias Detection** — checks for one-sided sourcing, cherry-picking, conflicts of interest

Optionally corroborates sources via DuckDuckGo web search (`SOURCE_SEARCH_DDGS=true`).

Sub-parameters: Traceability · Credibility · Instances · Recency · Cross-Verification · Bias Detection

### 🧠 Hallucination Check (VeritasAI)

Fully local ML pipeline — no external API calls:

- **FAISS** vector index over document chunks (sentence-transformers embeddings)
- **NLI model** for entailment / contradiction scoring
- **6 evaluators**: Factual Accuracy · Source Existence · Source Reliability · Consistency · Temporal Validity · Domain Alignment

### 📊 Scoring

All modules feed into a weighted **Trustworthiness Score**:

| Band | Score Range |
|---|---|
| ✅ Trusted | ≥ 0.80 |
| ⚠️ Needs Review | 0.60 – 0.80 |
| 🚨 High Risk | < 0.60 |

Module weights are user-adjustable via the sidebar (must sum to 100%).

---

## Optional Azure Enhancements

### Azure Document Intelligence

Replaces PyPDF2 for PDF parsing. Provides bounding boxes, table extraction, and handwriting detection.

```env
AZURE_ADI_ENABLED=true
AZURE_DOC_INTEL_KEY=<key>
AZURE_DOC_INTEL_ENDPOINT=<endpoint>
```

Install: `pip install azure-ai-documentintelligence==1.0.0b4`

### Azure Text Analytics PII

Registers Azure's cloud NLP as an additional Presidio recognizer alongside the default spaCy engine.

```env
AZURE_TEXT_ANALYTICS_KEY=<key>
AZURE_TEXT_ANALYTICS_ENDPOINT=<endpoint>
```

Install: `pip install azure-ai-textanalytics`

---

## Output

Each audit run produces a downloadable Excel workbook with:

- **Summary sheet** — overall trustworthiness score and risk band
- **Per-module sheets** — sub-parameter scores, weights, and reasoning
- **Color-coded scoring cards** for quick visual review

---

## Contributing

See [`.github/CONTRIBUTING.md`](.github/CONTRIBUTING.md) for setup, branching, and PR guidelines.

---

## License

Apache 2.0 — see `LICENSE` for details.
