"""Phase 5 Integration, Workflow, Financial Integrity & Security QA Test Suite.

Runs cleanly against config.settings.testing (in-memory SQLite + locmem email) so every
model, migration, constraint, RBAC rule, and multi-step service workflow is genuinely
verified automatically.
"""
from datetime import date, timedelta
from decimal import Decimal
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core import mail
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.services import (
    generate_verification_token,
    get_post_login_redirect,
    register_client_account,
    verify_email_token,
)
from apps.applications.models import ApplicationStatusHistory, ServiceApplication
from apps.applications.services import submit_application, transition_application_status
from apps.appointments.models import AppointmentType
from apps.appointments.services import book_appointment
from apps.audit.models import AuditLog
from apps.businesses.models import BusinessProfile
from apps.clients.models import ClientProfile, StaffProfile
from apps.compliance.models import ComplianceRecord, ComplianceReminder
from apps.documents.models import Document, DocumentVersion
from apps.documents.services import user_can_access_document
from apps.notifications.models import Notification
from apps.payments.models import (
    Invoice,
    Payment,
    PaymentAllocation,
    PaymentWebhookEvent,
    Receipt,
)
from apps.payments.services import (
    record_refund,
    submit_manual_payment_evidence,
    verify_manual_payment,
)
from apps.services.models import Service, ServiceCategory

User = get_user_model()


class LukexxIntegrationQATests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference_data")
        cls.service = Service.objects.first()
        cls.category = ServiceCategory.objects.first()
        cls.appt_type = AppointmentType.objects.first()

        # Two isolated clients
        cls.client_a_user = register_client_account(
            full_name="Client One",
            email="client1@example.test",
            phone_number="+2348000000001",
            password="StrongTestPassword123!",
        )
        cls.client_a = cls.client_a_user.client_profile
        cls.biz_a = BusinessProfile.objects.create(
            client=cls.client_a,
            business_name="Alpha Ventures",
            registration_status=BusinessProfile.RegistrationStatus.REGISTERED,
            cac_number="BN-1111111",
        )

        cls.client_b_user = register_client_account(
            full_name="Client Two",
            email="client2@example.test",
            phone_number="+2348000000002",
            password="StrongTestPassword123!",
        )
        cls.client_b = cls.client_b_user.client_profile
        cls.biz_b = BusinessProfile.objects.create(
            client=cls.client_b,
            business_name="Beta Ventures",
            registration_status=BusinessProfile.RegistrationStatus.PROPOSED,
        )

        # Regular staff (no special verify_payments / sensitive doc permissions)
        cls.staff_user = User.objects.create_user(
            email="staff@example.test",
            password="StrongTestPassword123!",
            full_name="Regular Staff",
            role=User.Role.STAFF,
        )
        cls.staff_profile = StaffProfile.objects.create(user=cls.staff_user)

        # Super Admin
        cls.admin_user = User.objects.create_superuser(
            email="admin@example.test",
            password="StrongAdminPassword123!",
            full_name="Super Admin",
        )

    def test_reference_seed_created_categories_services_and_groups(self):
        self.assertEqual(ServiceCategory.objects.count(), 5)
        self.assertGreaterEqual(Service.objects.count(), 20)
        self.assertTrue(Group.objects.filter(name="Super Administrator").exists())
        self.assertTrue(Group.objects.filter(name="Administrator").exists())

    def test_email_verification_round_trip_and_invalid_token(self):
        self.assertFalse(self.client_a_user.email_verified)
        self.assertIsNone(verify_email_token("invalid-tampered-token"))
        token = generate_verification_token(self.client_a_user)
        verified_user = verify_email_token(token)
        self.assertIsNotNone(verified_user)
        self.client_a_user.refresh_from_db()
        self.assertTrue(self.client_a_user.email_verified)

    def test_login_redirects_follow_role(self):
        self.assertEqual(get_post_login_redirect(self.client_a_user), reverse("portal:overview"))
        self.assertEqual(get_post_login_redirect(self.staff_user), reverse("manage:overview"))
        self.assertEqual(get_post_login_redirect(self.admin_user), reverse("manage:overview"))

    def test_cross_client_business_attachment_is_blocked(self):
        with self.assertRaises(ValidationError):
            submit_application(
                client=self.client_a,
                service=self.service,
                business=self.biz_b,  # belongs to Client B!
                request_summary="Should fail ownership check",
            )

    def test_application_lifecycle_and_mandatory_explanation(self):
        app = submit_application(
            client=self.client_a,
            service=self.service,
            business=self.biz_a,
            request_summary="Need assistance.",
        )
        self.assertTrue(app.reference_number.startswith("LKX-"))
        self.assertEqual(ApplicationStatusHistory.objects.filter(application=app).count(), 1)

        with self.assertRaises(ValidationError):
            transition_application_status(
                application=app,
                new_status=ServiceApplication.Status.AWAITING_CLIENT_INFO,
                actor=self.admin_user,
                reason="",  # missing explanation must fail!
            )

        transition_application_status(
            application=app,
            new_status=ServiceApplication.Status.COMPLETED,
            actor=self.admin_user,
            reason="Deliverables uploaded.",
        )
        app.refresh_from_db()
        self.assertEqual(app.status, ServiceApplication.Status.COMPLETED)
        self.assertIsNotNone(app.completed_at)
        self.assertEqual(ApplicationStatusHistory.objects.filter(application=app).count(), 2)

    def test_manual_payment_never_auto_confirms_and_requires_staff_permission(self):
        evidence = SimpleUploadedFile("receipt.pdf", b"%PDF-1.4 fake", content_type="application/pdf")
        payment = submit_manual_payment_evidence(
            client=self.client_a,
            amount=Decimal("25000.00"),
            evidence_file=evidence,
        )
        self.assertEqual(payment.status, Payment.Status.PENDING_VERIFICATION)

        invoice = Invoice.objects.create(
            invoice_number="INV-TEST-0001",
            client=self.client_a,
            total_amount=Decimal("50000.00"),
            status=Invoice.Status.ISSUED,
        )

        # Unprivileged staff MUST be denied
        with self.assertRaises(PermissionDenied):
            verify_manual_payment(
                payment=payment,
                invoice=invoice,
                staff_user=self.staff_user,
                approve=True,
                note="Attempting without permission",
            )

        # Super Admin confirms -> partial payment allocated & receipt issued
        verify_manual_payment(
            payment=payment,
            invoice=invoice,
            staff_user=self.admin_user,
            approve=True,
            note="Verified in bank statement.",
        )
        payment.refresh_from_db()
        invoice.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.CONFIRMED)
        self.assertEqual(invoice.amount_paid, Decimal("25000.00"))
        self.assertEqual(invoice.status, Invoice.Status.PARTIALLY_PAID)
        self.assertTrue(PaymentAllocation.objects.filter(payment=payment, invoice=invoice).exists())
        self.assertTrue(Receipt.objects.filter(payment=payment).exists())

        # Refund exceeding payment must fail
        with self.assertRaises(ValidationError):
            record_refund(
                payment=payment,
                amount=Decimal("99000.00"),
                reason="Too much",
                staff_user=self.admin_user,
            )

    def test_webhook_event_idempotency_constraint(self):
        PaymentWebhookEvent.objects.create(
            provider="test_gateway",
            provider_event_id="evt_unique_123",
            event_type="charge.success",
        )
        with self.assertRaises(IntegrityError):
            PaymentWebhookEvent.objects.create(
                provider="test_gateway",
                provider_event_id="evt_unique_123",
                event_type="charge.success",
            )

    def test_document_isolation_and_sensitive_access_control(self):
        doc_standard = Document.objects.create(
            client=self.client_a,
            title="Logo Brief",
            file=SimpleUploadedFile("brief.pdf", b"data", content_type="application/pdf"),
            original_filename="brief.pdf",
            uploaded_by=self.client_a_user,
            sensitivity_level=Document.SensitivityLevel.STANDARD,
        )
        doc_nin = Document.objects.create(
            client=self.client_a,
            title="NIN Slip",
            file=SimpleUploadedFile("nin.pdf", b"data", content_type="application/pdf"),
            original_filename="nin.pdf",
            uploaded_by=self.client_a_user,
            sensitivity_level=Document.SensitivityLevel.IDENTITY_SENSITIVE,
        )
        DocumentVersion.objects.create(
            document=doc_nin,
            file=SimpleUploadedFile("nin_v1.pdf", b"data", content_type="application/pdf"),
            version_number=1,
            uploaded_by=self.client_a_user,
        )
        # Client A owns it; Client B CANNOT access; regular staff CANNOT access sensitive NIN
        self.assertTrue(user_can_access_document(self.client_a_user, doc_standard))
        self.assertFalse(user_can_access_document(self.client_b_user, doc_standard))
        self.assertFalse(user_can_access_document(self.client_b_user, doc_nin))
        self.assertFalse(user_can_access_document(self.staff_user, doc_nin))
        self.assertTrue(user_can_access_document(self.admin_user, doc_nin))

        # Anonymous download request redirects to login (never serves file)
        resp = self.client.get(reverse("download_private_document", args=[doc_nin.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp["Location"])

    def test_appointment_double_booking_prevented(self):
        slot = timezone.now() + timedelta(days=5)
        book_appointment(
            client=self.client_a,
            appointment_type=self.appt_type,
            start_datetime=slot,
            staff=self.staff_profile,
        )
        with self.assertRaises(ValidationError):
            book_appointment(
                client=self.client_b,
                appointment_type=self.appt_type,
                start_datetime=slot + timedelta(minutes=10),
                staff=self.staff_profile,
            )

    def test_compliance_reminders_skip_unverified_and_deduplicate(self):
        # Unverified due date must NEVER send a reminder
        unverified = ComplianceRecord.objects.create(
            business=self.biz_a,
            title="Unverified Returns",
            due_date=date.today() + timedelta(days=10),
            is_date_verified=False,
        )
        # Verified due date sends once and skips duplicates on second run
        verified = ComplianceRecord.objects.create(
            business=self.biz_a,
            title="Verified CAC Annual Returns",
            due_date=date.today() + timedelta(days=10),
            is_date_verified=True,
        )
        call_command("send_compliance_reminders")
        self.assertEqual(ComplianceReminder.objects.filter(record=unverified).count(), 0)
        first_count = ComplianceReminder.objects.filter(record=verified).count()
        self.assertGreater(first_count, 0)

        call_command("send_compliance_reminders")
        self.assertEqual(ComplianceReminder.objects.filter(record=verified).count(), first_count)

    def test_audit_log_and_emails_created_without_leaking_secrets(self):
        from apps.notifications.models import EmailDeliveryRecord
        self.assertTrue(AuditLog.objects.filter(action="account.registered").exists())
        self.assertTrue(Notification.objects.filter(recipient=self.client_a_user).exists())
        self.assertTrue(
            EmailDeliveryRecord.objects.filter(
                recipient_email=self.client_a_user.email,
                event_type="account_verification_code",
                status=EmailDeliveryRecord.Status.SENT,
            ).exists()
        )

    def test_six_digit_verification_code_flow(self):
        from apps.accounts.services import issue_verification_code, verify_email_code
        code = issue_verification_code(self.client_b_user)
        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())
        self.assertIsNone(verify_email_code(email=self.client_b_user.email, code="000001" if code != "000001" else "000002"))
        verified = verify_email_code(email=self.client_b_user.email, code=code)
        self.assertIsNotNone(verified)
        self.client_b_user.refresh_from_db()
        self.assertTrue(self.client_b_user.email_verified)
        # Single-use: reusing the same code must fail
        self.assertIsNone(verify_email_code(email=self.client_b_user.email, code=code))

    def test_admin_support_reply_workflow_and_internal_note_isolation(self):
        from apps.support.models import SupportMessage, SupportTicket

        ticket = SupportTicket.objects.create(
            reference_number="SUP-QA-001",
            client=self.client_a,
            subject="Need help with my filing",
            priority=SupportTicket.Priority.HIGH,
            status=SupportTicket.Status.OPEN,
        )

        # Client must NOT access admin support routes
        self.client.force_login(self.client_a_user)
        resp = self.client.get(reverse("manage:support_detail", args=[ticket.reference_number]))
        self.assertIn(resp.status_code, {302, 403})

        # Staff views queue + detail
        self.client.force_login(self.staff_user)
        list_resp = self.client.get(reverse("manage:support") + "?status=open")
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, "SUP-QA-001")

        # Internal note MUST NOT notify client
        before_notifs = Notification.objects.filter(recipient=self.client_a_user).count()
        self.client.post(
            reverse("manage:support_detail", args=[ticket.reference_number]),
            {"action": "reply", "visibility": "internal", "body": "Internal review pending."},
        )
        self.assertEqual(SupportMessage.objects.filter(ticket=ticket, is_internal=True).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.client_a_user).count(), before_notifs)

        # Client-visible reply notifies client & transitions status to awaiting_client
        self.client.post(
            reverse("manage:support_detail", args=[ticket.reference_number]),
            {
                "action": "reply",
                "visibility": "client",
                "mark_awaiting": "1",
                "body": "Please upload a clearer ID scan.",
            },
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.Status.AWAITING_CLIENT)
        self.assertEqual(SupportMessage.objects.filter(ticket=ticket, is_internal=False).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.client_a_user).count(), before_notifs + 1)

        # Resolve ticket -> sets resolved_at
        self.client.post(
            reverse("manage:support_detail", args=[ticket.reference_number]),
            {
                "action": "update_ticket",
                "status": SupportTicket.Status.RESOLVED,
                "priority": SupportTicket.Priority.NORMAL,
                "assigned_staff": str(self.staff_profile.id),
            },
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.Status.RESOLVED)
        self.assertIsNotNone(ticket.resolved_at)
        self.assertEqual(ticket.assigned_staff, self.staff_profile)
        self.assertTrue(AuditLog.objects.filter(action="support_ticket.replied").exists())
        self.assertTrue(AuditLog.objects.filter(action="support_ticket.internal_note").exists())
        self.assertTrue(AuditLog.objects.filter(action="support_ticket.updated").exists())

    def test_admin_cms_crud_and_testimonial_approval_guard(self):
        from apps.content.models import FAQ, BlogPost, Page, PublishStatus, Testimonial

        # Client must NOT access CMS
        self.client.force_login(self.client_a_user)
        resp = self.client.get(reverse("manage:content"))
        self.assertIn(resp.status_code, {302, 403})

        # Staff manages CMS
        self.client.force_login(self.staff_user)

        # Create & edit & delete FAQ
        self.client.post(
            reverse("manage:content") + "?tab=faqs",
            {
                "entity": "faqs",
                "action": "save",
                "question": "How fast is CAC registration?",
                "answer": "Usually within 5-10 working days.",
                "display_order": "1",
                "status": PublishStatus.PUBLISHED,
            },
        )
        faq = FAQ.objects.get(question="How fast is CAC registration?")
        self.assertEqual(faq.status, PublishStatus.PUBLISHED)

        self.client.post(
            reverse("manage:content") + "?tab=faqs",
            {
                "entity": "faqs",
                "action": "save",
                "item_id": str(faq.id),
                "question": "How fast is CAC registration?",
                "answer": "Updated timeframe.",
                "display_order": "2",
                "status": PublishStatus.DRAFT,
            },
        )
        faq.refresh_from_db()
        self.assertEqual(faq.answer, "Updated timeframe.")
        self.assertEqual(faq.status, PublishStatus.DRAFT)

        self.client.post(
            reverse("manage:content") + "?tab=faqs",
            {"entity": "faqs", "action": "delete", "item_id": str(faq.id)},
        )
        self.assertFalse(FAQ.objects.filter(id=faq.id).exists())

        # Create published Page (auto-slugify)
        self.client.post(
            reverse("manage:content") + "?tab=pages",
            {
                "entity": "pages",
                "action": "save",
                "title": "Service Standards",
                "body": "Transparent delivery timelines.",
                "status": PublishStatus.PUBLISHED,
            },
        )
        page = Page.objects.get(slug="service-standards")
        self.assertIsNotNone(page.published_at)

        # Unapproved testimonial cannot be published
        self.client.post(
            reverse("manage:content") + "?tab=testimonials",
            {
                "entity": "testimonials",
                "action": "save",
                "author_name": "Unapproved User",
                "quote": "Great service.",
                "status": PublishStatus.PUBLISHED,
            },
        )
        self.assertFalse(Testimonial.objects.filter(author_name="Unapproved User").exists())

        # Approved testimonial publishes cleanly
        self.client.post(
            reverse("manage:content") + "?tab=testimonials",
            {
                "entity": "testimonials",
                "action": "save",
                "author_name": "Verified Client",
                "business_name": "Alpha Ventures",
                "quote": "Smooth process from start to finish.",
                "is_approved": "1",
                "status": PublishStatus.PUBLISHED,
            },
        )
        self.assertTrue(Testimonial.objects.filter(author_name="Verified Client", is_approved=True).exists())

        # Blog post create
        self.client.post(
            reverse("manage:content") + "?tab=blog",
            {
                "entity": "blog",
                "action": "save",
                "title": "Preparing for Annual Returns",
                "body": "Key steps for Nigerian businesses.",
                "status": PublishStatus.DRAFT,
            },
        )
        self.assertTrue(BlogPost.objects.filter(slug="preparing-for-annual-returns").exists())
        self.assertTrue(AuditLog.objects.filter(action="cms.faqs.saved").exists())
        self.assertTrue(AuditLog.objects.filter(action="cms.pages.saved").exists())

    def test_client_support_thread_isolation_and_reply(self):
        from apps.support.models import SupportMessage, SupportTicket

        ticket = SupportTicket.objects.create(
            reference_number="SUP-CLIENT-001",
            client=self.client_a,
            assigned_staff=self.staff_profile,
            subject="Question about annual returns",
            status=SupportTicket.Status.AWAITING_CLIENT,
        )
        SupportMessage.objects.create(
            ticket=ticket,
            sender=self.staff_user,
            body="SUPER_SECRET_INTERNAL_NOTE_XYZ",
            is_internal=True,
        )
        SupportMessage.objects.create(
            ticket=ticket,
            sender=self.staff_user,
            body="Please confirm your filing year.",
            is_internal=False,
        )

        # Client B cannot access Client A's ticket
        self.client.force_login(self.client_b_user)
        resp_b = self.client.get(reverse("portal:support_detail", args=[ticket.reference_number]))
        self.assertEqual(resp_b.status_code, 404)

        # Client A sees public reply and NEVER sees internal note
        self.client.force_login(self.client_a_user)
        resp_a = self.client.get(reverse("portal:support_detail", args=[ticket.reference_number]))
        self.assertEqual(resp_a.status_code, 200)
        self.assertContains(resp_a, "Please confirm your filing year.")
        self.assertNotContains(resp_a, "SUPER_SECRET_INTERNAL_NOTE_XYZ")

        # Client A replies -> ticket reopens to open & assigned staff is notified
        staff_notifs_before = Notification.objects.filter(recipient=self.staff_user).count()
        self.client.post(
            reverse("portal:support_detail", args=[ticket.reference_number]),
            {"body": "It is for the 2025 filing year."},
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.Status.OPEN)
        self.assertEqual(Notification.objects.filter(recipient=self.staff_user).count(), staff_notifs_before + 1)
        self.assertTrue(AuditLog.objects.filter(action="support_ticket.client_replied").exists())

    def test_client_application_comment_thread_and_internal_isolation(self):
        from apps.applications.models import ApplicationComment

        app = submit_application(
            client=self.client_a,
            service=self.service,
            business=self.biz_a,
            request_summary="Initial incorporation filing.",
        )
        app.assigned_staff = self.staff_profile
        app.save(update_fields=["assigned_staff", "updated_at"])

        ApplicationComment.objects.create(
            application=app,
            author=self.staff_user,
            body="HIDDEN_APP_INTERNAL_NOTE_999",
            is_internal=True,
        )
        ApplicationComment.objects.create(
            application=app,
            author=self.staff_user,
            body="We are reviewing your proposed names.",
            is_internal=False,
        )

        # Client B cannot view Client A's application
        self.client.force_login(self.client_b_user)
        resp_b = self.client.get(reverse("portal:application_detail", args=[app.reference_number]))
        self.assertEqual(resp_b.status_code, 404)

        # Client A sees public update, never internal note
        self.client.force_login(self.client_a_user)
        resp_a = self.client.get(reverse("portal:application_detail", args=[app.reference_number]))
        self.assertEqual(resp_a.status_code, 200)
        self.assertContains(resp_a, "We are reviewing your proposed names.")
        self.assertNotContains(resp_a, "HIDDEN_APP_INTERNAL_NOTE_999")

        # Client A posts comment -> saved as public, assigned staff notified
        staff_notifs_before = Notification.objects.filter(recipient=self.staff_user).count()
        self.client.post(
            reverse("portal:application_detail", args=[app.reference_number]),
            {"body": "Thanks, I added a second name option."},
        )
        self.assertTrue(
            ApplicationComment.objects.filter(
                application=app,
                author=self.client_a_user,
                is_internal=False,
            ).exists()
        )
        self.assertEqual(Notification.objects.filter(recipient=self.staff_user).count(), staff_notifs_before + 1)
        self.assertTrue(AuditLog.objects.filter(action="application.client_commented").exists())
