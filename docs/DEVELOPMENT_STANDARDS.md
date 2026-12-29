# Development Standards Alignment Record (`DEVELOPMENT_STANDARDS.md` v1.0)

**Status:** Approved & Active  
**Date Recorded:** 2026-12-28  

---

## Verified Project Alignment
- **Stack:** HTML5, Tailwind CSS, Vanilla JS, Python, Django (`6.0.11` in `.venv`), PostgreSQL (`psycopg 3.3.11` in `.venv`, local `postgresql-x64-19` running). No unapproved frontend frameworks.
- **Structure:** Modular monolith (`config/`, `apps/`, `templates/`, `static/`, `media/`, `docs/`, `tests/`, `.venv/`).
- **Backend Standards:** Thin views, domain logic in `services.py`, `DecimalField` for money, atomic transactions for multi-step operations, server-side RBAC decorators, private document storage & download streaming.
- **Security Standards:** CSRF, password validation (min 10 chars), signed verification tokens, scrubbed audit logging, `.env` excluded from Git, no secrets in code.
- **Frontend Standards:** Semantic HTML, accessible labels/focus, `Sora` + `Inter`, Lukexx brand palette, light default + dark toggle, double-submit prevention, consistent outline SVG icons.
- **Version Control:** Clean Git history on `main`, descriptive conventional commits (`feat`, `fix`, `docs`, `chore`), clean working tree.

## Open Items Tracked Honestly
- Live PostgreSQL 19 `migrate` & `seed_reference_data` pending owner's `.env` database password.
- 5 schema additions from [DATABASE_DESIGN_GAP_REVIEW.md](DATABASE_DESIGN_GAP_REVIEW.md) awaiting confirmation before regenerating migrations.
- `TESTING_AND_QA.md` and `DEPLOYMENT_GUIDE.md` will be produced during Phases 5 and 6 respectively.
