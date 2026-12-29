# Testing & Quality Assurance Strategy (`TESTING_AND_QA.md`)

**Version:** 1.0  
**Project:** Lukexx Technology Digital Business Platform  
**Status:** Phase 5 Active  

---

## 1. Test Suites

| Suite | File | Command (`.venv`) | Scope |
|---|---|---|---|
| **Backend Security Invariants** | `tests/test_backend_services.py` | `.\.venv\Scripts\python.exe manage.py test tests.test_backend_services` | Audit metadata scrubbing, upload extension/size validation |
| **Integration, Workflow & Security QA** | `tests/test_integration_qa.py` | `.\.venv\Scripts\python.exe manage.py test tests.test_integration_qa --settings=config.settings.testing` | Reference seeding, email verification, RBAC, cross-client isolation, application lifecycle, manual payment verification, partial allocations, refunds, webhook idempotency, document isolation & private downloads, appointment conflicts, compliance reminder deduplication |
| **Foundation Smoke Tests** | `tests/test_foundation.py` | Included in full test run | `AUTH_USER_MODEL`, `/health/` |

## 2. Running the Full Automated Suite
```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.settings.testing --verbosity=2
```

## 3. Manual / Pre-Launch QA Checklist (Required Before Phase 6 Sign-off)
- [ ] Run `migrate` & `seed_reference_data` against live **PostgreSQL 19** once `.env` is populated.
- [ ] Replace remaining Phase 2 mock-data view bindings inside `apps/clients/views.py` and `apps/reporting/views.py` with live authenticated queryset calls + `@client_required` / `@staff_required`.
- [ ] Configure & verify live **email delivery provider** (password reset, verification, status updates, reminders).
- [ ] Configure & verify live **payment gateway** sandbox + signed webhook test.
- [ ] Enable **Admin 2FA (TOTP)** and login rate limiting.
- [ ] Cross-device visual & responsive walkthrough (mobile 375px, tablet 768px, desktop 1440px, light & dark modes).
