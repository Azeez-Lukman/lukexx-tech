# Deployment Guide — Render Test Run (`DEPLOYMENT_GUIDE.md`)

**Project:** Lukexx Technology Digital Business Platform  
**Status:** Test-Run Ready (Free-tier Render Blueprint)  

> **Important Production Warning:** Render's **free tier** is great for test runs, previewing UI, and verifying PostgreSQL migrations. Before onboarding real paying clients or storing sensitive NIN/identity documents, upgrade to persistent private object storage (e.g., S3/R2), live SMTP email, automated backups, Admin 2FA, and a paid database plan.

---

## Option A — One-Click Blueprint Deploy (Recommended)

1. Sign in to [Render](https://dashboard.render.com/).
2. Click **New +** → **Blueprint**.
3. Connect GitHub and select **`Azeez-Lukman/lukexx-tech`**.
4. Render reads **`render.yaml`** automatically and creates:
   - **`lukexx-db`** (PostgreSQL database)
   - **`lukexx-tech`** (Python web service running `./build.sh` and `gunicorn config.wsgi:application`)
5. Click **Apply**. Render automatically sets `DJANGO_SECRET_KEY`, `DATABASE_URL`, `RENDER_EXTERNAL_HOSTNAME`, runs `collectstatic`, `migrate`, and `seed_reference_data`.

## Option B — Manual Web Service Setup

If creating manually instead of Blueprint:
- **Build Command:** `./build.sh`
- **Start Command:** `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
- **Health Check Path:** `/health/`
- **Environment Variables:**
  - `DJANGO_SETTINGS_MODULE=config.settings.production`
  - `PYTHON_VERSION=3.13.3`
  - `DJANGO_SECRET_KEY=<generate-strong-random-key>`
  - `DATABASE_URL=<Render PostgreSQL Internal URL>`
  - `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` *(until real email provider is configured)*

## Post-Deploy Smoke Check
1. Open `https://<your-render-url>/health/` → should return `{"status": "ok"}`.
2. Open `https://<your-render-url>/` → Public Website with new hero image & Tailwind styles.
3. Open `https://<your-render-url>/portal/` → Client Portal preview.
4. Open `https://<your-render-url>/manage/` → Admin Dashboard preview.
