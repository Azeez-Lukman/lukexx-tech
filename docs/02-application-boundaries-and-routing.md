# Application Boundaries & Routing Strategy

**Document ID:** ARCH-002  
**Version:** 1.0  
**Status:** Phase 0 Baseline  

---

## 1. Django App Responsibilities

Each app owns one cohesive business domain. Cross-app writes should go through service functions where side effects (notifications, audit logs, status history) are required.

| App | Domain Owner | Core Responsibilities |
|---|---|---|
| `core` | Shared foundation | Abstract base models (UUID/timestamps), RBAC mixins/decorators, AuditLog, reporting query helpers, CSV/Excel export utils, health check |
| `accounts` | Identity & Access | Custom `User` model (email login), `ClientProfile`, `StaffProfile`, `Role`/`Permission` groups, email verification, password reset, login attempt throttling, 2FA for admins |
| `businesses` | Client Businesses | `BusinessProfile` (proposed/unregistered vs registered), CAC number, business category/industry, current business journey stage |
| `catalog` | Service Catalogue | `ServiceCategory`, `Service`, `ServiceRequirement`, configurable form schemas (JSON), pricing models (`fixed`, `custom_quote`, `consultation_first`), active/inactive status |
| `applications` | Service Delivery | `Application` (unique ref number), `ApplicationStatusHistory`, `ApplicationNote` (internal vs client-visible), `Task` assignment & progress |
| `documents` | Secure File Vault | `Document`, `DocumentReview`, file type/size validation, private download streaming with server-side permission checks, sensitive document flags (NIN/identity) |
| `billing` | Finance | `Quotation`, `QuotationItem`, `Invoice`, `Payment` (online & manual evidence upload + staff verification), `Receipt`, `Refund` |
| `notifications` | Messaging | `Notification` (in-platform), `EmailLog`, event-driven email dispatch (no WhatsApp in v1) |
| `compliance` | Regulatory Tracking | `ComplianceType`, `ComplianceRecord` (CAC annual returns first), verified due dates, reminder schedule, filing history |
| `support` | Helpdesk | `SupportTicket`, `SupportMessage` (internal vs client-visible), priority, assignment, status lifecycle |
| `appointments` | Scheduling | `AppointmentType`, `StaffAvailability`, `Appointment`, double-booking prevention, reschedule/cancel rules |
| `growth` | Business Journey | `JourneyStage`, `BusinessGoal`, `GrowthMilestone`, `ProgressReview` |
| `cms` | Public Content | `CMSPage`, `BlogPost`, `FAQ`, `Testimonial`, `Announcement`, `SiteSetting`, draft/publish/archive workflow, SEO metadata |
| `portal` | Presentation Orchestration | Thin view/routing layer for Public Website, Client Portal, and Admin Dashboard templates (keeps domain apps clean) |

## 2. Routing Strategy

All routes follow predictable, REST-friendly, minimal-click paths.

| Interface | URL Prefix | Namespace | Audience |
|---|---|---|---|
| **Public Website** | `/` | `public` | Prospective clients, general public |
| **Authentication** | `/accounts/` | `accounts` | Public / All users |
| **Client Portal** | `/portal/` | `portal` | Authenticated Clients |
| **Admin Dashboard** | `/manage/` | `manage` | Super Admin & authorised Staff |
| **Django Admin** | `/django-admin/` | `admin` | Super Admin only (2FA in prod) |
- `/` — Homepage
- `/about/` — About Us (mission, vision, values, promise, approach)
- `/services/` — All 5 service categories overview
- `/services/<category_slug>/` — Category detail (optional filtered view)
- `/services/<category_slug>/<service_slug>/` — Reusable service detail page + requirements + Apply/Consult CTA
- `/business-growth/` — Five-stage journey + resources + consultancy highlights
- `/blog/` & `/blog/<slug>/` — Blog & Resources (Phase 1 template / CMS-backed in Phase 4)
- `/contact/` — Contact details, form, WhatsApp link
- `/book-consultation/` — Public consultation entry point
- `/auth/register/` — Client registration
- `/auth/login/` — Sign in (redirects Clients → `/portal/`, Staff/Admin → `/dashboard/`)
- `/auth/logout/` — POST-only sign out
- `/auth/verify-email/<token>/` — Email verification
- `/auth/password-reset/` — Password reset flow

### 2.2 Client Portal (`/portal/`)
All routes require authenticated verified `Client` (or permitted test/admin preview in dev).
- `/portal/` — Dashboard overview (active applications, pending actions, upcoming appointments, contextual compliance & growth summary)
- `/portal/applications/` — List & filter applications (tab: Active / Completed / All)
- `/portal/applications/new/` — Guided service application (with optional `?service=<slug>` pre-selection)
- `/portal/applications/<ref>/` — Unified application detail (tabs: Overview · Timeline · Documents · Payments & Quotes · Messages)
- `/portal/businesses/` — Manage multiple business profiles (proposed & registered)
- `/portal/businesses/<uuid>/` — Business detail (includes contextual Compliance & Growth tabs)
- `/portal/payments/` — Payments, invoices, receipts, quotations (tabbed)
- `/portal/documents/` — Document centre (filter: Action Required / Submitted / Deliverables)
- `/portal/appointments/` — Upcoming & past appointments + book new
- `/portal/support/` — Support tickets & conversation history
- `/portal/notifications/` — In-platform notification centre
- `/portal/settings/` — Personal profile, password, preferences, account status

### 2.3 Administrative Dashboard (`/dashboard/`)
All routes require authenticated `Staff` or `Super Admin` + granular server-side permission checks.
- `/dashboard/` — Operations overview (role-filtered KPIs)
- `/dashboard/clients/` — Client directory & detail
- `/dashboard/services/` — Service catalogue & form configuration
- `/dashboard/applications/` — Applications queue & detail (tabs: Overview · Tasks · Documents · Billing · Notes)
- `/dashboard/businesses/` — Business records & compliance tracking
- `/dashboard/payments/` — Invoices, manual payment verification queue, receipts, refunds, quotations
- `/dashboard/documents/` — Document review queue & deliverables
- `/dashboard/tasks/` — Assigned tasks & staff appointments (tabbed)
- `/dashboard/support/` — Support ticket queue
- `/dashboard/content/` — CMS pages, blog, FAQs, testimonials, announcements
- `/dashboard/reports/` — Client, service, financial & operational reports + CSV/Excel export
- `/dashboard/settings/` — Staff, roles & permissions, audit logs, system settings

### 2.4 Technical Endpoints
- `/health/` — Minimal uptime check (no sensitive data)
- `/documents/<uuid>/download/` — Authenticated, permission-checked private file streaming (never public media URLs)
- `/webhooks/payments/<provider>/` — Signature-verified payment gateway webhook (Phase 4)
- `/django-admin/` — Restricted to `is_superuser` + 2FA in production
