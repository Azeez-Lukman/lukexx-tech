# Production Email Deliverability Guide

Lukexx Technology sends transactional emails (6-digit verification codes, password resets, support replies, and application updates) using multipart **HTML + plain-text** templates.

Using personal Gmail SMTP works for local testing, but messages often land in **Spam/Junk**, and **Render Free tier may block outbound SMTP port 587**.

For reliable inbox delivery in production, switch to a **custom domain** with an **HTTP API provider** (Resend or Brevo).

## 1. Choose a Provider (Both Supported Out of the Box)

- **Resend** — `apps.notifications.email_backends.ResendEmailBackend`
- **Brevo** — `apps.notifications.email_backends.BrevoEmailBackend`

Both backends live in `apps/notifications/email_backends.py` and use Python's standard library (zero extra packages).

## 2. Verify Your Domain with SPF, DKIM, and DMARC

In your provider dashboard, add your domain (e.g. `lukexxtech.com` or `mail.lukexxtech.com`). Add the DNS records they give you at your domain registrar / Cloudflare:

| Record Type | Host | Purpose |
|---|---|---|
| `TXT` (SPF) | `@` (or `mail`) | Authorises the provider to send on behalf of your domain |
| `CNAME` / `TXT` (DKIM) | Provided by Resend/Brevo | Cryptographically signs every outgoing email |
| `TXT` (DMARC) | `_dmarc` | Tells Gmail/Outlook to trust verified mail (`v=DMARC1; p=quarantine; rua=mailto:postmaster@yourdomain.com`) |

Start DMARC with `p=none` while testing, then tighten to `p=quarantine` once SPF and DKIM both pass.

## 3. Set Environment Variables on Render

### Option A — Resend
```env
EMAIL_BACKEND=apps.notifications.email_backends.ResendEmailBackend
RESEND_API_KEY=re_your_api_key_here
DEFAULT_FROM_EMAIL=Lukexx Technology <no-reply@yourdomain.com>
```

### Option B — Brevo
```env
EMAIL_BACKEND=apps.notifications.email_backends.BrevoEmailBackend
BREVO_API_KEY=xkeysib_your_api_key_here
DEFAULT_FROM_EMAIL=Lukexx Technology <no-reply@yourdomain.com>
```

## 4. Test & Verify

1. Register a test client account on the live site.
2. Open the received email in Gmail → click `⋮` → **Show original**.
3. Confirm all three show **PASS**:
   - `SPF: PASS`
   - `DKIM: PASS`
   - `DMARC: PASS`

> Never commit API keys or SMTP App Passwords to Git. Store them strictly in `.env` (local) or Render Environment Variables (production).
