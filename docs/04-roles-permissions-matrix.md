# User Roles & Permissions Matrix

**Document ID:** SEC-001  
**Version:** 1.0  
**Status:** Phase 0 Baseline  

---

## 1. Role Categories

The platform defines **three primary roles**:
1. **Super Administrator (`super_admin`)** — full system control, mandatory 2FA in production.
2. **Staff (`staff`)** — restricted access granted via explicit permission groups (least-privilege by default).
3. **Client (`client`)** — strict self-service access scoped **only** to their own account and businesses.

> **Enforcement Rule:** Every permission check MUST be enforced on the server (Django views, querysets, object-level ownership checks, and download endpoints). Hiding UI buttons is never sufficient.

## 2. Permission Matrix

Legend: **Full** = create/read/update/manage · **Own** = scoped to authenticated client's records · **Assigned** = scoped to assigned items / granted permission · **View** = read-only · **—** = no access

| Module / Capability | Super Admin | Staff (by Permission) | Client |
|---|:---:|:---:|:---:|
| System settings & configuration | Full | — | — |
| Staff accounts & role assignments | Full | — | — |
| Audit logs | Full | View *(if granted)* | — |
| Client accounts & profiles | Full | View / Update *(if granted)* | Own |
| Business profiles | Full | View / Update *(if granted)* | Own |
| Service catalogue & forms | Full | View / Manage *(if granted)* | View *(published only)* |
| Service applications | Full | Assigned / Queue *(if granted)* | Own (create/view) |
| Internal application notes | Full | Assigned *(if granted)* | **— (never visible)** |
| Tasks | Full | Assigned *(update)* | — |
| Documents (standard) | Full | Assigned review *(if granted)* | Own upload / deliverables |
| Documents (sensitive NIN/identity) | Full *(audited)* | Explicit `view_sensitive_documents` only *(audited)* | Own only *(masked views)* |
| Quotations | Full | Create / Send *(if granted)* | Own (view/accept/decline) |
| Invoices & receipts | Full | Manage *(if granted)* | Own (view/download) |
| Manual payment verification | Full | Explicit `verify_payments` only | **— (evidence upload only)** |
| Refunds | Full | Explicit `manage_refunds` only | View own |
| Compliance records & deadlines | Full | Manage *(if granted)* | Own (view & request filing) |
| Appointments & availability | Full | Assigned / Manage *(if granted)* | Own (book/reschedule/cancel) |
| Support tickets & replies | Full | Assigned / Manage *(if granted)* | Own |
| Internal support notes | Full | Assigned *(if granted)* | **— (never visible)** |
| Business growth goals & milestones | Full | Manage *(if granted)* | Own (view/track) |
| CMS (pages, blog, FAQs, SEO) | Full | Manage *(if granted)* | View *(published only)* |
| Reports & CSV/Excel exports | Full | Scoped *(if granted)* | — |
| Notifications | Full | Own | Own |
| Django Admin (`/django-admin/`) | Full *(2FA)* | — | — |

## 3. Recommended Default Staff Permission Bundles

Administrators can compose custom roles from Django permissions; these ready-made bundles simplify setup:
- **Operations Officer:** Applications, Tasks, Documents (standard), Businesses, Compliance.
- **Identity & Compliance Specialist:** Above + `view_sensitive_documents` (strictly audited).
- **Finance Officer:** Quotations, Invoices, Payments, `verify_payments`, Receipts, Refunds, Financial Reports.
- **Customer Support Officer:** Support Tickets, Appointments, Client View, Notifications.
- **Content Manager:** CMS Pages, Blog, FAQs, Testimonials, Announcements, SEO Metadata.

## 4. Object-Level Ownership Check Rules
- Every client query filters explicitly by `client=request.user` (or `business__owner=request.user`).
- Unauthorised access returns `404` or `403` without leaking whether another client's record exists.
- Sensitive document access and manual payment confirmations always write an immutable `AuditLog` entry.
