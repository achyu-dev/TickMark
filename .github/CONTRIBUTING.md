# 🤝 Contributing to TickMark

Thank you for your interest in contributing to **TickMark**! This document provides guidelines and instructions for setting up your development environment and contributing to the project.

<details>
<summary>📚 Table of Contents</summary>

- 🤝 Contributing to TickMark
- 🚧 Getting Started
  - 🌐 Deployment Environment
  - 🔄 Development Workflow
- 🛠️ Development Environment Setup
  - Prerequisites
  - Setup
  - Set Up Environment Variables
  - Git Hooks
  - Pre-commit Hooks
- 🧰 Running the Application
- 🧪 Testing and Code Quality
  - Pre-commit Hooks
  - Linting & Formatting
  - Writing Tests
- 🚀 Submitting Changes
  - 🔀 Create a Branch
  - ✏️ Make and Commit Changes
  - 📤 Push and Open a Pull Request
- ❓ Need Help?
- 🔐 Security
- ✨ Code Style Guide
  - ✅ General Guidelines
  - 📝 Docstrings & Comments
- 🏷️ GitHub Labels
- 🧩 Feature Suggestions
- 📄 License

</details>

## 🚧 Getting Started

All work happens on branches of this repository — forks are not accepted. Create a feature branch for your changes; it stays isolated from the main codebase until it is reviewed and merged.

### 🌐 Deployment Environment

We do not have any deployment environments as the project is still in planning stages. Feel free to add one later.

### 🔄 Development Workflow

The standard workflow for contributing is as follows:

1. Clone the repository to your local machine (ask a maintainer for write access if you don't have it).
2. Install git hooks by running:

```bash
bash .githooks/install.sh
```

3. Create a new branch for your feature or bug fix.
4. Make your changes and commit them with clear, descriptive messages.
5. Push your branch to this repository on GitHub.
6. Create a Pull Request (PR) against the repository's `dev` branch (not `main`).
7. Wait for review and feedback from the maintainers, address any comments or suggestions.
8. Once approved, your changes will be merged into the `dev` branch.
9. After all pre-commit and CI checks pass, deployment to staging is triggered automatically.
10. Production deployment is performed manually by authorized maintainers after successful staging validation.

> [!WARNING]
> Please note that you will not be able to push directly to either the `dev` or `main` branches of the repository. All
> PRs must be raised from a feature branch of this repository (PRs from forks are rejected automatically) and target the `dev` branch. Direct PRs to `main` will be closed.

## 🛠️ Development Environment Setup

TickMark is a **Python/Streamlit** application. There is no separate frontend process.

### Prerequisites

- **Python 3.11** or higher
- **Git**
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** (recommended) or pip

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/achyu-dev/TickMark.git
cd TickMark

# 2. Install all dependencies (uv creates and manages the venv automatically)
uv sync --extra dev

# Or with pip
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

> [!NOTE]
> `uv sync` installs the spaCy `en_core_web_lg` model automatically via the URL dependency in `pyproject.toml`. No separate `python -m spacy download` step is needed.

### Set Up Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | ✅ | OpenRouter API key (source verification LLM) |
| `GEMINI_API_KEY` | ✅ | Google Gemini API key (PII LLM backend) |
| `LLM_BACKEND` | optional | `openrouter` (default) or `gemini` |
| `OPENROUTER_MODEL_SOURCE_VERIFICATION` | optional | Override the source verification model |
| `AZURE_ADI_ENABLED` | optional | `true` to use Azure Document Intelligence for PDF parsing |
| `AZURE_DOC_INTEL_KEY` | optional | Azure Document Intelligence API key |
| `AZURE_DOC_INTEL_ENDPOINT` | optional | Azure Document Intelligence endpoint |
| `AZURE_TEXT_ANALYTICS_KEY` | optional | Azure Text Analytics key (enhances Presidio PII) |
| `AZURE_TEXT_ANALYTICS_ENDPOINT` | optional | Azure Text Analytics endpoint |
| `SOURCE_SEARCH_DDGS` | optional | `true` to supplement source verification with DuckDuckGo |

### Git Hooks

Install the project's custom git hooks (enforces commit message format, branch naming, etc.):

```bash
bash .githooks/install.sh
```

### Pre-commit Hooks

We use pre-commit hooks to enforce code quality automatically before every commit:

```bash
# With uv
uv run pre-commit install

# Or with pip (activate venv first)
pre-commit install
```

## 🧰 Running the Application

```bash
# With uv
uv run streamlit run app.py

# Or with pip (activate venv first)
source .venv/bin/activate   # Windows: .venv\Scripts\activate
streamlit run app.py
```

The application will open at `http://localhost:8501`. Use the sample PDFs in `test_data/` to exercise each audit module.

## 🧪 Testing and Code Quality

We enforce code quality and correctness using `pre-commit`, which runs formatters, linters, and checks automatically before every commit.

### Pre-commit Hooks

The following checks are enforced:

* ✅ `ruff` for linting and formatting (with auto-fix)
* ✅ `end-of-file-fixer`, `trailing-whitespace`, `check-yaml`, `check-toml`, `requirements-txt-fixer` for formatting
* ✅ `check-added-large-files` to prevent accidental large file commits
* ✅ `debug-statements` to prevent committed `print()` or `pdb`

> [!WARNING]
> You will not be able to commit code that fails these checks.

### Linting & Formatting

All Python linting and formatting is handled by [`ruff`](https://docs.astral.sh/ruff/). The project is configured with:

- **Line length:** 120 characters
- **Target version:** Python 3.11
- **Quote style:** Double quotes
- **Docstring format:** Google-style
- **Lint rules:** `E` (pycodestyle errors), `F` (pyflakes), `W` (warnings), `UP` (pyupgrade), `I` (imports), `C90` (complexity), `D` (docstrings), `ANN` (annotations), `TYP` (type checking), `N` (naming), `Q` (quotes), `RET` (return types)

Run all checks manually:

```bash
uv run pre-commit run --all-files
```

Or run ruff directly:

```bash
uv run ruff check .
uv run ruff format .
```

### CI Workflows

The following GitHub Actions workflows run automatically on push and pull requests:

- **Lint** — Runs `ruff check` and `ruff format --check` across Python 3.11, 3.12, and 3.13.
- **Pre-Commit Checks** — Installs all dependencies and runs `pre-commit run --all-files` across Python 3.11, 3.12, and 3.13.

### Writing Tests

There are no automated tests yet — contributions here are very welcome! 🙌

When adding tests:

* Write tests for all new features and bug fixes
* Place them in the `tests/` directory
* Name your test files and functions with the `test_` prefix

## 🚀 Submitting Changes

### 🔀 Create a Branch

Start by creating a new branch for your work:

```bash
git checkout -b your-feature-name
```

Replace `your-feature-name` with a descriptive name related to the change (e.g., `fix-citation-parser` or `feat-add-coherence-check`).

### ✏️ Make and Commit Changes

After making your changes, commit them with a clear, conventional message:

```bash
git add .
git commit -m "fix: resolve citation parsing issue for nested references"
```

Use [Conventional Commits](https://www.conventionalcommits.org/) to keep commit history consistent:

| Type        | Use for…                                       |
|-------------|------------------------------------------------|
| `feat:`     | New features                                   |
| `fix:`      | Bug fixes                                      |
| `docs:`     | Documentation changes                          |
| `style:`    | Formatting (no code change)                    |
| `refactor:` | Code changes that aren't bug fixes or features |
| `test:`     | Adding or modifying tests                      |
| `chore:`    | Maintenance (build, deps, etc.)                |

### 📤 Push and Open a Pull Request

1. Push your branch to this repository:
   ```bash
   git push origin your-feature-name
   ```

2. Open a Pull Request (PR) on GitHub targeting the `dev` branch.

3. In your PR:
   * Use a clear and descriptive title
   * Include a summary of your changes
   * Link any related issues using `Closes #issue-number`
   * Add screenshots, terminal output, or examples if relevant

After your PR is merged into `dev`, all pre-commit and CI checks will run automatically. Once approved, your PR will be merged into the `dev` branch. Changes are promoted from `dev` to `main` manually by maintainers via the **Promote to Production** workflow.

## ❓ Need Help?

If you get stuck or have questions:

1. Check the [README.md](../README.md) for setup and usage info.
2. Review [open issues](https://github.com/achyu-dev/TickMark/issues) or [pull requests](https://github.com/achyu-dev/TickMark/pulls) to see if someone else encountered the same problem.
3. Open a new issue if you're facing something new or need clarification.

## 🔐 Security

If you discover a security vulnerability, **please do not open a public issue**.

Instead, report it privately by contacting the maintainers. We take all security concerns seriously and will respond promptly.

## ✨ Code Style Guide

To keep the codebase clean and maintainable, please follow these conventions:

### ✅ General Guidelines

* Write clean, readable code
* Use meaningful variable and function names
* Avoid large functions; keep logic modular and composable
* Use Python 3.11+ syntax when appropriate (e.g., `match`, `|` union types)
* Keep imports sorted and remove unused ones (handled automatically via `ruff`)
* Use type annotations on all public function signatures (enforced by `ANN` rules)
* Follow naming conventions (enforced by `N` rules)
* Keep function complexity manageable (enforced by `C90` rules)

### 📝 Docstrings & Comments

* Add docstrings to all public functions, classes, and modules (enforced by `D` rules)
* Use [Google-style docstrings](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings) as configured in pyproject.toml
* Write comments when logic is non-obvious and avoid restating the code

Example:

```python
def validate_citation(text: str, source_url: str) -> bool:
    """Validates that a citation in the text matches the referenced source.

    Args:
        text: The citation text to validate.
        source_url: The URL of the original source.

    Returns:
        True if the citation is accurate, False otherwise.
    """
```

## 🏷️ GitHub Labels

We use GitHub labels to categorize and prioritize issues and pull requests. Here's a guide to help you understand what each label means:

### 🧑‍💻 Contribution Level

| Label              | Description                                                   |
|--------------------|---------------------------------------------------------------|
| `good first issue` | 🟢 Simple, well-scoped tasks good for first-time contributors |
| `help wanted`      | 🟡 Maintainers are actively seeking help on this issue        |

### 🐞 Bug & Error Handling

| Label       | Description                                                 |
|-------------|-------------------------------------------------------------|
| `bug`       | 🔴 A defect or unexpected behavior in the application       |
| `invalid`   | 🚫 The issue/PR is not valid or based on a misunderstanding |
| `wontfix`   | ❌ The issue is acknowledged but will not be fixed           |
| `duplicate` | 📑 This issue or PR duplicates an existing one              |

### ✨ Feature Development

| Label         | Description                                             |
|---------------|---------------------------------------------------------|
| `enhancement` | 🟢 A request or proposal for improvement or new feature |
| `feature`     | 🌟 Work related to adding a new capability              |
| `question`    | ❓ Request for clarification or discussion               |

### 📚 Documentation

| Label           | Description                                          |
|-----------------|------------------------------------------------------|
| `documentation` | 📘 Updates to README, docstrings, or inline comments |

### 🧪 Testing & CI/CD

| Label             | Description                                                       |
|-------------------|-------------------------------------------------------------------|
| `tests and ci/cd` | 🧪 Changes or issues related to testing or continuous integration |

### 🔍 Core Functionality

| Label              | Description                                                  |
|--------------------|--------------------------------------------------------------|
| `fact-checking`    | 🔍 Factual inconsistency detection logic                     |
| `citation-check`   | 📎 Citation integrity verification                           |
| `coherence-check`  | 🧠 Logical coherence analysis                                |
| `api`              | ⚙️ Core application and route handlers                       |

### 🧠 Meta / Organization

| Label        | Description                                         |
|--------------|-----------------------------------------------------|
| `discussion` | 🗣️ Open-ended conversation about project direction |

> [!NOTE]
> When opening or triaging issues and PRs, feel free to suggest an appropriate label. Maintainers will review and apply them accordingly.

## 🏗️ Architecture Overview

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

## 🧩 Feature Suggestions

If you want to propose a new feature:

1. Check if it already exists in [issues](https://github.com/achyu-dev/TickMark/issues)
2. Open a new issue using the **"Feature Request"** template if available
3. Clearly explain the use case, proposed solution, and any relevant context

## 📄 License

By contributing to this repository, you agree that your contributions will be licensed under the **Apache License 2.0**. See `LICENSE` for full license text.
