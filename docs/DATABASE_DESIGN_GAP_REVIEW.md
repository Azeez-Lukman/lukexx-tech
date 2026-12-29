# Database Design Gap Review (`DATABASE_DESIGN.md` v1.0 vs Phase 3 Models)

**Date:** 2026-12-28  
**Status:** Reviewed — Zero live migrations applied yet (safe to refine cleanly)  

---

## 1. Already Aligned (Matches Specification)
- Custom email-based `accounts.User` (UUID PK, `email_verified`, roles)
- `clients.ClientProfile` & `StaffProfile`
- `businesses.BusinessProfile` (proposed vs registered, optional `cac_number` with partial unique index, 5 journey stages)
- `services.ServiceCategory`, `Service` (`NUMERIC(14,2)`, `currency="NGN"`, JSON form/workflow config), `ServiceRequirement`
- `applications.ServiceApplication`, `ApplicationStatusHistory`, `ApplicationTask`, `ApplicationComment` (`is_internal`)
- `payments.Quotation`, `QuotationItem`, `Invoice`, `InvoiceItem`, `Payment`, `PaymentAllocation`, `Receipt`, `Refund`
- `documents.Document` (private UUID storage path, `sensitivity_level`), `DocumentReview`, `DocumentAccessRecord`
- `notifications.Notification`, `NotificationPreference`, `EmailDeliveryRecord`
- `compliance.ComplianceRecord` (`is_date_verified`), `ComplianceReminder`, `ComplianceActivity`
- `support.SupportTicket`, `SupportMessage` (`is_internal`)
- `appointments.AppointmentType`, `StaffAvailability`, `Appointment` (unique confirmed slot)
- `growth.BusinessGoal`, `GrowthMilestone`, `ProgressReview`
- `content.Page`, `FAQ`, `Testimonial`, `Announcement`, `BlogPost`
- `audit.AuditLog` (secret/NIN scrubbed), `ReportExportRecord`

## 2. Recommended High-Value Additions Identified
Because live `migrate` has not been executed against PostgreSQL 19 yet, these gaps can be added cleanly before the first migration:

| # | Gap / Model | Section in `DATABASE_DESIGN.md` | Benefit |
|---|---|---|---|
| 1 | `payments.PaymentWebhookEvent` (`unique(provider, provider_event_id)`) | 8.8 | Guarantees idempotent online payment webhook handling |
| 2 | `documents.DocumentVersion` | 9.3 | Preserves version history when rejected documents are replaced |
| 3 | `content.CMSSection` (FK → `Page`) | 16.2 | Structured editable sections per CMS page |
| 4 | `clients.ClientProfile.client_reference` | 5.1 | Human-readable unique client reference |
| 5 | `Administrator` Django Group (add alongside `Super Administrator`, `Staff`, etc.) | 4.3 | Matches the 4 initial role groups explicitly |

## 3. Minor Naming Alignment Notes (No Functional Loss)
- `applications.ApplicationComment.is_internal` ↔ `visibility` (`client_visible` / `internal_only`): equivalent boolean separation enforced server-side.
- `tasks` are cleanly housed in `apps/applications/models.py` (`ApplicationTask`) per modular simplicity; no extra `tasks` app required unless non-application tasks grow significantly.
- `User.full_name` vs `first_name`/`last_name`: `full_name` matches Master Blueprint Section 8.1 ("Full name, Email, Phone, Password") and keeps registration minimal.

## 4. Approval Requested
Please confirm whether to apply the **5 recommended additions** in Section 2 before proceeding into **Phase 5 — Integration, Security & Quality Assurance**.
