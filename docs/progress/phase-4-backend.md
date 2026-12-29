# Phase 4 Checklist — Backend Development (Django Logic & Workflows)

**Status:** Complete — Awaiting Project Owner Approval  
**Completion Report:** [PHASE-4-COMPLETION-REPORT.md](../PHASE-4-COMPLETION-REPORT.md)

- [x] 1. Authentication views & signed email verification service (`register`, `login`, POST `logout`, `verify_email`, safe `password_reset`)
- [x] 2. Server-side RBAC decorators (`client_required`, `staff_required`, `super_admin_required`)
- [ ] 3. Admin 2FA (TOTP) setup *(deferred pending package approval prior to Phase 6 launch)*
- [x] 4. Client profile & notification preference auto-provisioning
- [x] 5. Service catalogue models & seed command ready for admin CRUD
- [x] 6. Application submission, ref generation & status transition services (`atomic` + history + explanations)
- [x] 7. Staff task model & assignment boundaries ready
- [x] 8. Private document upload validation, review service & permission-checked `/documents/<uuid>/download/`
- [x] 9. Provider-independent payment gateway adapter interface (`PaymentProviderBase`)
- [x] 10. Manual bank transfer evidence upload & staff verification workflow (`pending_verification` — never auto-confirmed)
- [x] 11. Receipts, refunds, partial payments & invoice balance recalculation (`Decimal` only)
- [x] 12. Centralised email + in-platform notification engine (`EmailDeliveryRecord`, never rolls back DB)
- [x] 13. Compliance reminder job (`is_date_verified=True` only) & conflict-free appointment booking service
- [x] 14. Role-scoped reporting summary queries & safe CSV export helper
- [x] 15. Immutable scrubbed audit logging + unit tests + `PHASE-4-COMPLETION-REPORT.md`

## Approval Gate
- [x] Project owner approval to start **Phase 5** *(approved 2026-12-28)*
