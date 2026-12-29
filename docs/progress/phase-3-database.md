# Phase 3 Checklist — Database Development (PostgreSQL & Models)

**Status:** Not Started

- [ ] 1. Confirm local PostgreSQL installation & install `psycopg[binary]`
- [ ] 2. `accounts`: User, ClientProfile, StaffProfile & role groups
- [ ] 3. `businesses`: BusinessProfile (proposed vs registered), contacts
- [ ] 4. `services`: ServiceCategory, Service, ServiceRequirement, document/form/workflow config
- [ ] 5. `applications`: ServiceApplication, ApplicationStatusHistory, ApplicationTask, ApplicationComment
- [ ] 6. `payments`: Quotation, QuotationItem, Invoice, InvoiceItem, Payment, PaymentAllocation, Refund
- [ ] 7. `documents`: Document, DocumentReview, DocumentAccessRecord
- [ ] 8. `notifications`: Notification, NotificationPreference, EmailDeliveryRecord
- [ ] 9. `compliance`: ComplianceRecord, ComplianceReminder, ComplianceActivity
- [ ] 10. `support`: SupportTicket, SupportMessage, SupportAssignment
- [ ] 11. `appointments`: AppointmentType, StaffAvailability, Appointment
- [ ] 12. `content`: Page, PageSection, FAQ, Testimonial, Announcement, BlogPost
- [ ] 13. `growth`: BusinessGoal, GrowthMilestone, GrowthTask, ProgressReview
- [ ] 14. `audit`: AuditLog, ReportExportRecord
- [ ] 15. Apply PostgreSQL constraints, precision rules (`NUMERIC(14,2)`), and indexes
- [ ] 16. Run migrations, seed structural reference data only (no fake client/payment records), and verify schema
- [ ] 17. Produce `PHASE-3-COMPLETION-REPORT.md`

## Approval Gate
- [ ] Project owner approval to start **Phase 4**
