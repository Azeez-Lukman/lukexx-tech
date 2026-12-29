# Lukexx Technology — System Architecture Specification

**Document ID:** ARCH-001  
**Version:** 1.0  
**Status:** Phase 0 Baseline (Pending Approval)  
**Legal Entity:** Lukexx Business and Technology Limited  
**Public Brand:** Lukexx Technology  

---

## 1. Architecture Style

The platform is designed as a **modular monolithic Django web application** backed by a single **PostgreSQL** database.

This avoids unnecessary microservice overhead while keeping clear domain boundaries so individual modules remain maintainable and ready for future expansion (e.g., mobile apps, WhatsApp notifications, additional payment providers, multi-branch operations).

```mermaid
flowchart TB
    subgraph Clients["User Interfaces (Responsive HTML5 + Tailwind CSS + JS)"]
        PUB["Public Corporate Website"]
        PORTAL["Self-Service Client Portal"]
        ADMIN["Admin Dashboard & Staff Workspace"]
    end

    subgraph Django["Modular Django Monolith"]
        URL["Unified URL Router"]
        MW["Security, Auth, Rate-Limit & Audit Middleware"]
        
        subgraph CoreModules["Core Domain Modules"]
            ACC["accounts (Auth, RBAC, Profiles)"]
            BIZ["businesses (Client Business Profiles)"]
            CAT["catalog (Services & Pricing)"]
            APP["applications (Lifecycle & Tasks)"]
            DOC["documents (Secure File Vault)"]
            BIL["billing (Quotes, Invoices, Payments)"]
        end
        
        subgraph OpsModules["Operations & Growth Modules"]
            NOTIF["notifications (Email + In-App)"]
            COMP["compliance (Annual Returns)"]
            SUP["support (Tickets & Notes)"]
            APPT["appointments (Scheduling)"]
            GRW["growth (Journey & Milestones)"]
            CMS["cms (Pages, Blog, SEO)"]
            CORE["core (Audit Logs, Reports, Utils)"]
        end
    end

    subgraph Data["Storage & External Integrations (Configurable)"]
        PG[("PostgreSQL Database")]
        FILES["Private Object / Local Media Storage"]
        EMAIL["Email Delivery Provider (TBD)"]
        PAY["Payment Gateway (TBD)"]
    end

    Clients --> URL --> MW --> CoreModules
    MW --> OpsModules
    CoreModules --> PG
    OpsModules --> PG
    DOC --> FILES
    NOTIF --> EMAIL
    BIL --> PAY
```

## 2. Three Integrated Interfaces

| Interface | URL Prefix | Audience | Purpose |
|---|---|---|---|
| **Public Website** | `/` | Prospective clients, general public | Brand presentation, service discovery, Business Growth journey, contact & consultation entry points, registration/login |
| **Client Portal** | `/portal/` | Authenticated Clients | Self-service dashboard, business profiles, service applications, documents, payments/invoices/receipts, appointments, support, notifications, contextual compliance & growth |
| **Admin Dashboard** | `/dashboard/` | Super Admin & authorised Staff | Centralised operations, clients, service catalogue, applications, tasks, document review, payment verification, compliance, support, CMS, reports, audit logs, settings |
| **Django Admin** | `/django-admin/` *(configurable/obscured in prod)* | Super Admin only | Low-level technical administration & emergency recovery (never exposed to clients or general staff) |

All three interfaces share:
- One authentication & session system (`accounts`).
- One RBAC & server-side permission layer (`accounts` + `core`).
- One PostgreSQL database.
- One design system (light default + optional dark theme, `Sora` + `Inter`, Lukexx brand tokens).

## 3. Simplicity-First Principle

Per Master Blueprint Section 4, backend richness must **never** clutter the UI:
- **Public navigation (6 items):** Home · About · Services · Business Growth · Contact · Client Portal
- **Client Portal navigation:** grouped cleanly around Overview, Applications, Businesses, Payments, Documents, Appointments, Support, with Notifications in the top bar and Profile/Settings in the user menu. Compliance reminders and Business Growth progress surface contextually on the dashboard, business profiles, and relevant service views.
- **Admin Dashboard navigation:** grouped around Overview, Clients, Services & Applications, Business Records, Payments, Documents, Tasks & Appointments, Support, Website Content, Reports, and Settings & Access Management — filtered dynamically by staff permissions.
- **Reusable templates:** one service-detail template serves all 5 service categories; tabs, accordions, drawers, and modals replace unnecessary sub-pages.

## 4. Environment Configuration Strategy

Settings are split into three modules under `config/settings/`:
- `base.py` — shared configuration, installed apps, middleware, template/static setup, security defaults, logging structure.
- `development.py` — `DEBUG=True`, console email backend, local private file storage, relaxed HTTPS cookies for localhost, mock payment verification adapter for dev testing only.
- `production.py` — `DEBUG=False`, strict HTTPS/HSTS, secure cookies, mandatory `SECRET_KEY` & PostgreSQL env vars, configured SMTP/email provider, private cloud/server storage, real payment gateway keys, structured logging.

All secrets and environment-specific values are loaded from environment variables (`.env` locally, never committed to Git).

## 5. External Integrations (Pending Selection)

No external provider is assumed or hard-coded. Each integration sits behind an adapter interface so providers can be plugged in without rewriting business logic:

| Integration | Status | Adapter Location |
|---|---|---|
| Payment Gateway (online payments) | TBD | `apps/billing/services/payment_providers.py` (Phase 4) |
| Email Delivery Provider | TBD | Django Email Backend (`config/settings/`) |
| Private File Storage | TBD (local private disk in dev) | Django `STORAGES` (`config/settings/`) |
| Domain & Hosting Infrastructure | TBD | Phase 6 deployment config |
| Backup & Recovery | TBD | Phase 6 operations runbook |
| 2FA (Admin) | Planned (`django-otp` or TOTP) | `apps/accounts/` (Phase 4) |

## 6. Future Expansion Readiness

The modular monolith keeps clean extension points for:
- REST API layer (Django REST Framework) for future mobile apps.
- Additional notification channels (e.g., WhatsApp) inside `apps/notifications/`.
- Additional payment gateways inside `apps/billing/`.
- Additional compliance obligation types inside `apps/compliance/`.
- Multi-branch / department scoping inside `apps/accounts/` and `apps/applications/`.
- Automated stage recommendations inside `apps/growth/`.
