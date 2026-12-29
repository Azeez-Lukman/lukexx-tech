# Security & Data Protection Baseline (NDPA-Aware)

**Document ID:** SEC-002  
**Version:** 1.0  
**Status:** Phase 0 Baseline  

---

## 1. Foundational Security Controls
- **Password Security:** Django PBKDF2/Argon2 hashing, strong password validators, never store plaintext.
- **Account Verification:** Time-limited signed email verification & password reset tokens.
- **Login Protection:** Rate limiting and lockout/throttling on login, registration, and password reset endpoints.
- **Sessions:** `HttpOnly`, `SameSite=Lax`, `Secure` (production) cookies with sensible expiry and rotation on login/privilege change.
- **2FA for Administrators:** Mandatory TOTP two-factor authentication for Super Admins before production launch (Phase 4/6).
- **CSRF & XSS:** Django CSRF middleware enabled globally; auto-escaping templates; avoid `|safe` on untrusted/user content.
- **SQL Injection:** Exclusive use of Django ORM parameterised queries.
- **HTTPS & Headers:** HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` in production.

## 2. Sensitive Data Handling (NIN & Identity Documents)
In consideration of Nigerian data protection requirements (NDPA / NDPR):
- **Data Minimisation:** Collect NIN and identity details *only* when required by the specific service.
- **No Unnecessary Logging:** Never write NINs, passwords, tokens, or payment secrets to application logs or error reports.
- **Masked Display:** Display masked values in summary views (e.g., `*******1234`) and require explicit permission for full access.
- **Private Document Storage:** Store uploads outside the public web root / in private storage buckets. Serve strictly via `/documents/<uuid>/download/` after server-side ownership/role verification and audit logging.
- **Upload Validation:** Enforce strict allowlist of extensions + MIME inspection + max file size limits (e.g., 10 MB per document, configurable).
- **Retention & Deletion:** Support documented retention windows and controlled deletion/anonymisation procedures for closed/expired sensitive identity records (final legal policy pending owner sign-off).

## 3. Audit Logging & Monitoring
Immutable `AuditLog` entries capture:
- Actor, role, IP address (where appropriate), timestamp, action, target entity (`type`, `id`), safe metadata diff (no secrets/NINs).
- Mandatory events: failed/successful admin logins, permission changes, sensitive document views/downloads, manual payment confirmations/rejections, refunds, role updates, compliance deadline edits.

## 4. Secrets & Source Control
- `.env` is gitignored. Only `.env.example` with blank/placeholder keys is committed.
- Never hard-code API keys, SMTP credentials, payment secrets, or database passwords.
