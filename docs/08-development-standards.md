# Development Standards & Governance

**Document ID:** GOV-001  
**Version:** 1.0  
**Status:** Phase 0 Baseline  

---

## 1. Local Environment Overview
- **Git:** `2.54.0` installed
- **Python:** `3.14.5` installed *(Note: verify Django & PostgreSQL driver wheel availability in Phase 3; if any package lacks Python 3.14 wheels, use Python 3.12/3.13 virtual environment or latest compatible releases — will confirm before Phase 3.)*
- **Node.js:** `v24.18.0` installed (for Tailwind CSS CLI builds)
- **PostgreSQL:** Not currently on `PATH` (must be installed locally or run via Docker before Phase 3 database migrations).

## 2. Coding Standards
- **Python / Django:** Follow PEP 8, clear type hints on service functions, thin views / fat service helpers, modular apps with explicit `urls.py` and `services/`.
- **Templates & CSS:** Reusable partials under `templates/components/`, Tailwind utility classes mapped to Lukexx brand tokens, minimal vanilla JS modules under `static/js/`.
- **Naming:** Descriptive, consistent English names matching business domain terms from the Master Blueprint.
- **No Premature Complexity:** Avoid Celery/Redis/Docker until actually needed for async scale; start cleanly with Django management commands / lightweight scheduling patterns documented for Phase 4/6.

## 3. Git Workflow
- Initialise repository on `main` branch.
- Make clean, logical commits per milestone/phase.
- Never commit `.env`, `venv/`, `node_modules/`, `__pycache__/`, local databases, or private uploaded files.

## 4. Phase Governance Checklist
Every phase ends with:
1. Completion report (`docs/PHASE-X-COMPLETION-REPORT.md`).
2. Honest list of completed items, tests run, open issues, limitations, and pending decisions.
3. Explicit approval from the project owner before starting the next phase.
