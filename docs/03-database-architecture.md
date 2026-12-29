# Database Architecture Plan (PostgreSQL)

**Document ID:** DB-001  
**Version:** 1.0  
**Status:** Phase 0 Baseline (Implementation in Phase 3)  
**Database Engine:** PostgreSQL  

---

## 1. Design Conventions

- **Primary Keys:** UUIDv4 for externally exposed business entities (applications, documents, invoices, businesses, tickets) to prevent ID enumeration; BigAutoField acceptable for pure internal lookup/join tables.
- **Timestamps:** Every core table inherits `created_at` (`TIMESTAMPTZ`, indexed where queried) and `updated_at` (`TIMESTAMPTZ`).
- **Soft Delete / Archival:** Records with financial, legal, or audit significance (applications, payments, invoices, receipts, documents, users) use status flags or `archived_at` — never hard-deleted via casual UI actions.
- **Money Fields:** `NUMERIC(14, 2)` with explicit `currency` (`CHAR(3)`, default `NGN`). Never use floating-point types for money.
- **Naming:** Explicit snake_case table/column names, clear foreign-key `on_delete` policies (`PROTECT` for financial/audit references, `CASCADE` only for tightly owned child items).
- **Sensitive Data:** NIN and identity fields are minimised, access-controlled, masked in list views, and excluded from application logs.

## 2. Entity Domains (All 28 Required Domains)

| # | Domain | Django App | Key Table(s) |
|---|---|---|---|
| 1 | User Accounts | `accounts` | `accounts_user` |
| 2 | User Profiles | `accounts` | `accounts_client_profile` |
| 3 | Staff Profiles | `accounts` | `accounts_staff_profile` |
| 4 | Roles & Permissions | `accounts` | `auth_group`, `auth_permission`, `accounts_role_profile` |
| 5 | Business Profiles | `businesses` | `businesses_profile` |
| 6 | Service Categories | `catalog` | `catalog_category` |
| 7 | Services | `catalog` | `catalog_service` |
| 8 | Service Requirements | `catalog` | `catalog_service_requirement` |
| 9 | Applications | `applications` | `applications_application` |
| 10 | Application Status History | `applications` | `applications_status_history` |
| 11 | Tasks | `applications` | `applications_task` |
| 12 | Documents | `documents` | `documents_document`, `documents_activity_log` |
| 13 | Quotations | `billing` | `billing_quotation`, `billing_quotation_item` |
| 14 | Invoices | `billing` | `billing_invoice`, `billing_invoice_line` |
| 15 | Payments | `billing` | `billing_payment`, `billing_payment_evidence` |
| 16 | Receipts | `billing` | `billing_receipt` |
| 17 | Refunds | `billing` | `billing_refund` |
| 18 | Notifications | `notifications` | `notifications_notification`, `notifications_email_log` |
| 19 | Compliance Records | `compliance` | `compliance_type`, `compliance_record` |
| 20 | Appointments | `appointments` | `appointments_type`, `appointments_availability`, `appointments_appointment` |
| 21 | Support Tickets | `support` | `support_ticket` |
| 22 | Support Messages | `support` | `support_message` |
| 23 | Business Goals | `growth` | `growth_goal` |
| 24 | Growth Milestones | `growth` | `growth_milestone` |
| 25 | Progress Reviews | `growth` | `growth_review` |
| 26 | CMS Pages | `cms` | `cms_page`, `cms_faq`, `cms_testimonial`, `cms_announcement`, `cms_site_setting` |
| 27 | Blog Posts | `cms` | `cms_blog_post` |
| 28 | Audit Logs | `core` | `core_audit_log` |

*Supporting tables:* `applications_note` (separates `is_internal` staff notes from client-visible notes), `growth_journey_stage` (the 5 stages: Idea, Startup, Establishment, Growth, Sustainability).

## 3. Core Relationship Overview

```mermaid
erDiagram
    USER ||--o| CLIENT_PROFILE : has
    USER ||--o| STAFF_PROFILE : has
    USER ||--o{ BUSINESS_PROFILE : owns
    USER ||--o{ APPLICATION : submits
    BUSINESS_PROFILE ||--o{ APPLICATION : relates_to
    SERVICE_CATEGORY ||--o{ SERVICE : groups
    SERVICE ||--o{ SERVICE_REQUIREMENT : defines
    SERVICE ||--o{ APPLICATION : requested_in
    APPLICATION ||--o{ APPLICATION_STATUS_HISTORY : tracks
    APPLICATION ||--o{ APPLICATION_NOTE : records
    APPLICATION ||--o{ TASK : contains
    APPLICATION ||--o{ DOCUMENT : attaches
    APPLICATION ||--o{ QUOTATION : quoted_by
    APPLICATION ||--o{ INVOICE : billed_by
    INVOICE ||--o{ PAYMENT : receives
    PAYMENT ||--o| RECEIPT : issues
    PAYMENT ||--o{ REFUND : reverses
    BUSINESS_PROFILE ||--o{ COMPLIANCE_RECORD : tracks
    BUSINESS_PROFILE ||--o{ BUSINESS_GOAL : pursues
    BUSINESS_GOAL ||--o{ GROWTH_MILESTONE : breaks_into
    BUSINESS_PROFILE ||--o{ PROGRESS_REVIEW : reviewed_by
    USER ||--o{ SUPPORT_TICKET : opens
    SUPPORT_TICKET ||--o{ SUPPORT_MESSAGE : contains
    USER ||--o{ APPOINTMENT : books
    STAFF_PROFILE ||--o{ APPOINTMENT : handles
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ AUDIT_LOG : triggers
```

## 4. Key Integrity Constraints & Indexes

### Constraints
- `accounts_user.email`: `UNIQUE`, stored lower-cased.
- `businesses_profile`: `CHECK` constraint distinguishing `registration_status` (`proposed`, `pending_registration`, `registered`); `cac_number` unique when non-null (`partial unique index`).
- `applications_application.reference_number`: `UNIQUE` (e.g., `LKX-2026-000123`).
- `billing_quotation.reference_number`, `billing_invoice.invoice_number`, `billing_receipt.receipt_number`, `billing_payment.transaction_reference`: `UNIQUE`.
- `billing_payment.amount > 0`, `billing_refund.amount > 0`.
- `billing_payment_evidence`: uploading evidence sets payment status to `pending_verification` — **never** `confirmed` automatically.
- `appointments_appointment`: exclusion/uniqueness validation preventing overlapping confirmed bookings for the same staff member.
- `documents_document`: `sensitivity_level` (`standard`, `restricted`, `identity_sensitive`).

### Critical Indexes
- `applications_application (client_id, status, created_at DESC)`
- `applications_application (assigned_staff_id, status)`
- `applications_task (assigned_to_id, status, due_date)`
- `documents_document (application_id, review_status)`
- `billing_invoice (client_id, status, due_date)`
- `billing_payment (status, paid_at DESC)`
- `compliance_record (due_date, status)` — for daily reminder jobs
- `appointments_appointment (staff_id, start_time, status)`
- `notifications_notification (recipient_id, is_read, created_at DESC)`
- `core_audit_log (actor_id, created_at DESC)` and `(entity_type, entity_id)`
- `cms_page (slug, status)` and `cms_blog_post (slug, status, published_at DESC)`

## 5. Seed Data Plan (Phase 3)
Initial migrations/fixtures will seed only structural reference data (NOT fake client/payment records):
- The 5 **Service Categories** and their catalog services (marked clearly as draft/unpriced until approved pricing is provided).
- The 5 **Business Journey Stages**.
- Default **Role Groups** (Super Admin, Operations Staff, Finance Staff, Support Staff, Content Editor).
- Default **Compliance Type**: CAC Annual Returns.
- Default **Appointment Types** (e.g., General Consultation, CAC Advisory, Website/Digital Discovery).
