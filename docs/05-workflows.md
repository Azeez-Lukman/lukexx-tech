# Core Platform Workflows

**Document ID:** FLOW-001  
**Version:** 1.0  
**Status:** Phase 0 Baseline  

---

## 1. Client Onboarding Workflow
1. Visitor clicks **Register** on public website (`/auth/register/`).
2. Enters **Full name, Email, Phone number, Password** (minimal required fields).
3. Account created as `is_active=True`, `email_verified=False`; verification email sent.
4. Client clicks verification link → `email_verified=True`.
5. Guided onboarding prompts client to complete personal profile and *optionally* add a Business Profile (never mandatory at sign-up).
6. Client lands on `/portal/` dashboard ready to explore or apply for services.

## 2. Service Application Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Submitted
    Submitted --> UnderReview
    UnderReview --> AwaitingClientInfo
    AwaitingClientInfo --> UnderReview
    UnderReview --> PaymentPending
    PaymentPending --> InProgress : Payment / Quote Confirmed
    UnderReview --> InProgress : Prepaid / No Payment Required
    InProgress --> OnHold
    OnHold --> InProgress
    InProgress --> Completed : Deliverables Uploaded
    Completed --> Closed
    Submitted --> Cancelled
    UnderReview --> Rejected
    PaymentPending --> Cancelled
    Rejected --> Closed
    Cancelled --> Closed
```

- Every application receives a unique reference (`LKX-YYYY-XXXXXX`).
- Every status transition logs an `ApplicationStatusHistory` entry (`from_status`, `to_status`, `changed_by`, `reason`, `client_visible`, `timestamp`).
- Transitions to `Awaiting Client Information` or `Rejected` require a clear client-facing explanation.
- Internal staff notes never appear in the client timeline.

## 3. Pricing, Quotation & Payment Verification

Three supported pricing models per service:
1. **Fixed Pricing** → Invoice generated automatically upon application submission/review → Online Payment or Manual Bank Transfer.
2. **Custom Quotation** → Staff prepares itemised quote with validity period & payment terms → Client accepts/declines → Accepted quote converts to Invoice.
3. **Consultation First** → Client books consultation → Staff scopes work → Issues custom quotation or fixed invoice.

### Online Payment Flow
1. Client initiates payment via configured gateway adapter.
2. Gateway callback / webhook signature is verified server-side.
3. Only after verified gateway confirmation does `Payment` become `confirmed`, updating invoice balance, generating a `Receipt`, logging audit trail, and sending email confirmation.

### Manual Bank Transfer Flow
1. Client views approved Lukexx bank transfer instructions on the invoice.
2. Client uploads proof of payment (image/PDF).
3. Payment status is set to **`pending_verification`** *(never automatically confirmed)*.
4. Staff with `verify_payments` permission reviews bank statement + evidence.
5. **Confirm** → marks `confirmed`, updates invoice balance, issues `Receipt`, emails client, logs `AuditLog`.  
   **Reject** → marks `rejected` with explanation, emails client to resubmit.

Partial payments are supported where permitted on the invoice, tracking `amount_paid` and `balance_due`.

## 4. Document Review & Delivery
1. Client uploads required document against an application/requirement slot.
2. Server validates MIME/extension, file size limit, and stores file in private storage with random UUID filename.
3. Staff reviews → **Approve** or **Reject** (with clear rejection reason).
4. If rejected, client is notified and can upload a replacement version (previous version retained in history unless retention policy dictates deletion).
5. Staff uploads final deliverables → client notified and downloads via permission-checked `/documents/<uuid>/download/`.

## 5. Compliance & Annual Returns Reminders
1. Verified compliance record created for a registered business (e.g., CAC Annual Returns) with confirmed `due_date`. *(Never auto-invented.)*
2. Scheduled task checks upcoming/overdue records daily (e.g., 60 / 30 / 14 / 7 days before due date and overdue alerts).
3. Sends email + in-platform notification and creates follow-up staff tasks when overdue.
4. Client can click **Request Filing Assistance** directly from the record to start an application pre-linked to that business.

## 6. Support Tickets
1. Client opens ticket (subject, category, message, optional linked application/business).
2. Ticket assigned to authorised support staff.
3. Conversation alternates between client messages and staff replies (internal notes stay hidden).
4. Status flow: `open` → `in_progress` / `awaiting_client` → `resolved` → `closed`.
5. Email sent on staff reply and resolution.

## 7. Appointment Scheduling
1. Admin defines appointment types (duration, buffer, cancellation window) and staff availability blocks.
2. Client selects type and available slot → server locks/validates slot uniqueness to prevent double-booking.
3. Confirmation email sent to client and assigned staff.
4. Reminders sent prior to slot; reschedule/cancel enforced against configured rules.

## 8. Business Growth Tracking
1. Business profile holds one of the 5 stages: **Idea → Startup → Establishment → Growth → Sustainability** (stages never restrict access to any service).
2. Authorised staff/clients record goals, milestones, recommendations, and periodic progress reviews.
3. Surfaced cleanly inside the Client Portal overview and Business Profile detail view.
