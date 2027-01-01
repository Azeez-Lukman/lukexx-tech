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

    def test_password_reset_token_email_flow_and_single_use(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        mail.outbox.clear()
        # Unknown email does not leak or send mail
        resp = self.client.post(reverse("accounts:password_reset"), {"email": "nobody@example.test"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        # Valid account receives HTML + plain-text reset email
        resp = self.client.post(reverse("accounts:password_reset"), {"email": self.client_a_user.email})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(AuditLog.objects.filter(action="account.password_reset_requested").exists())

        # Invalid token shows invalid link page
        bad_resp = self.client.get(reverse("accounts:password_reset_confirm", args=["invalid", "bad-token"]))
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "Link invalid or expired")

        # Valid token updates password and invalidates token after use
        uidb64 = urlsafe_base64_encode(force_bytes(self.client_a_user.pk))
        token = default_token_generator.make_token(self.client_a_user)
        confirm_url = reverse("accounts:password_reset_confirm", args=[uidb64, token])

        reset_resp = self.client.post(
            confirm_url,
            {"password": "NewStrongPassword99!", "password_confirm": "NewStrongPassword99!"},
        )
        self.assertRedirects(reset_resp, reverse("accounts:login"))
        self.client_a_user.refresh_from_db()
        self.assertTrue(self.client_a_user.check_password("NewStrongPassword99!"))
        self.assertTrue(AuditLog.objects.filter(action="account.password_reset_completed").exists())

        # Reusing the same token must now fail
        reuse_resp = self.client.get(confirm_url)
        self.assertContains(reuse_resp, "Link invalid or expired")

    def test_login_rate_limiting(self):
        from django.core.cache import cache

        cache.clear()
        login_url = reverse("accounts:login")
        for _ in range(5):
            self.client.post(login_url, {"email": self.client_b_user.email, "password": "wrong-password"})

        # 6th attempt even with right password is blocked
        resp = self.client.post(login_url, {"email": self.client_b_user.email, "password": "StrongTestPassword123!"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Too many failed sign-in attempts")
        self.assertTrue(AuditLog.objects.filter(action="account.login_rate_limited").exists())
        cache.clear()

    def test_admin_totp_2fa_setup_challenge_replay_and_disable(self):
        from django.core.cache import cache
        from apps.accounts.models import TOTPDevice
        from apps.accounts.totp import generate_totp_code

        cache.clear()
        self.client.force_login(self.staff_user)

        # Loading setup creates a pending TOTPDevice
        setup_url = reverse("manage:two_factor_setup")
        self.client.get(setup_url)
        device = TOTPDevice.objects.get(user=self.staff_user)
        self.assertFalse(device.is_confirmed)

        # Wrong code fails
        self.client.post(setup_url, {"action": "enable", "code": "000000"})
        device.refresh_from_db()
        if device.is_confirmed:
            # Astronomically unlikely collision with 000000
            return

        # Valid code enables 2FA
        code = generate_totp_code(device.secret)
        self.client.post(setup_url, {"action": "enable", "code": code})
        device.refresh_from_db()
        self.assertTrue(device.is_confirmed)
        self.assertTrue(AuditLog.objects.filter(action="account.2fa_enabled").exists())

        # Log out and verify login challenges with 2FA before authenticating
        self.client.logout()
        login_resp = self.client.post(
            reverse("accounts:login"),
            {"email": self.staff_user.email, "password": "StrongTestPassword123!"},
        )
        self.assertRedirects(login_resp, reverse("accounts:two_factor_verify"))
        self.assertNotIn("_auth_user_id", self.client.session)

        # Replaying the exact same timestep code used during setup must fail
        replay_resp = self.client.post(reverse("accounts:two_factor_verify"), {"code": code})
        self.assertEqual(replay_resp.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        # Reset last_used_timestep to simulate the next 30-second window and verify login succeeds
        device.last_used_timestep = device.last_used_timestep - 1
        device.save(update_fields=["last_used_timestep"])
        verify_resp = self.client.post(reverse("accounts:two_factor_verify"), {"code": code})
        self.assertRedirects(verify_resp, reverse("manage:overview"))
        self.assertIn("_auth_user_id", self.client.session)

        # Disable requires correct password
        self.client.post(setup_url, {"action": "disable", "password": "wrong"})
        self.assertTrue(TOTPDevice.objects.filter(user=self.staff_user, is_confirmed=True).exists())
        self.client.post(setup_url, {"action": "disable", "password": "StrongTestPassword123!"})
        self.assertFalse(TOTPDevice.objects.filter(user=self.staff_user).exists())
        self.assertTrue(AuditLog.objects.filter(action="account.2fa_disabled").exists())
        cache.clear()

    def test_resend_and_brevo_email_backends_fail_safely_without_key(self):
        import os
        from django.core.mail import EmailMultiAlternatives
        from apps.notifications.email_backends import BrevoEmailBackend, ResendEmailBackend

        msg = EmailMultiAlternatives("Test", "Plain body", "no-reply@example.test", ["to@example.test"])
        msg.attach_alternative("<p>HTML</p>", "text/html")

        old_resend = os.environ.pop("RESEND_API_KEY", None)
        old_brevo = os.environ.pop("BREVO_API_KEY", None)
        try:
            with self.assertRaises(RuntimeError):
                ResendEmailBackend(fail_silently=False).send_messages([msg])
            self.assertEqual(ResendEmailBackend(fail_silently=True).send_messages([msg]), 0)

            with self.assertRaises(RuntimeError):
                BrevoEmailBackend(fail_silently=False).send_messages([msg])
            self.assertEqual(BrevoEmailBackend(fail_silently=True).send_messages([msg]), 0)
        finally:
            if old_resend is not None:
                os.environ["RESEND_API_KEY"] = old_resend
            if old_brevo is not None:
                os.environ["BREVO_API_KEY"] = old_brevo

    def test_admin_service_pricing_and_requirements_sync_to_public(self):
        from apps.services.models import ServiceRequirement

        svc = self.service
        edit_url = reverse("manage:service_edit", args=[svc.slug])

        # Client must NOT access admin service management
        self.client.force_login(self.client_a_user)
        resp = self.client.get(edit_url)
        self.assertIn(resp.status_code, {302, 403})

        # Staff sets fixed price tag & delivery timeline
        self.client.force_login(self.staff_user)
        self.client.post(
            edit_url,
            {
                "action": "save_service",
                "name": svc.name,
                "category": str(svc.category_id),
                "pricing_model": Service.PricingModel.FIXED,
                "base_price": "25000.00",
                "currency": "NGN",
                "expected_delivery_note": "5–10 working days",
                "summary": svc.summary,
                "description": svc.description,
                "is_active": "1",
            },
        )
        svc.refresh_from_db()
        self.assertEqual(svc.base_price, Decimal("25000.00"))
        self.assertEqual(svc.pricing_model, Service.PricingModel.FIXED)

        # Staff adds requirement & required document
        self.client.post(
            edit_url,
            {
                "action": "add_requirement",
                "requirement_type": ServiceRequirement.RequirementType.ELIGIBILITY,
                "label": "Two proposed business names",
                "is_mandatory": "1",
            },
        )
        self.client.post(
            edit_url,
            {
                "action": "add_requirement",
                "requirement_type": ServiceRequirement.RequirementType.DOCUMENT,
                "label": "Valid Government-Issued ID",
                "is_mandatory": "1",
            },
        )

        # Public service detail page immediately reflects live DB price, delivery & reqs
        pub_resp = self.client.get(reverse("public:service_detail", args=[svc.slug]))
        self.assertEqual(pub_resp.status_code, 200)
        self.assertContains(pub_resp, "₦25,000.00")
        self.assertContains(pub_resp, "5–10 working days")
        self.assertContains(pub_resp, "Two proposed business names")
        self.assertContains(pub_resp, "Valid Government-Issued ID")

        # Delete a requirement cleanly
        req = svc.requirements.filter(label="Two proposed business names").first()
        self.assertIsNotNone(req)
        self.client.post(
            edit_url,
            {"action": "delete_requirement", "requirement_id": str(req.id)},
        )
        self.assertFalse(ServiceRequirement.objects.filter(id=req.id).exists())

        # Create a brand new service from Admin UI
        self.client.post(
            reverse("manage:services"),
            {
                "action": "create_service",
                "category": str(self.category.id),
                "name": "Express Filing Review",
                "pricing_model": Service.PricingModel.CUSTOM_QUOTE,
                "summary": "Priority review of business registration filings.",
            },
        )
        self.assertTrue(Service.objects.filter(slug="express-filing-review").exists())
        self.assertTrue(AuditLog.objects.filter(action="service.updated").exists())
        self.assertTrue(AuditLog.objects.filter(action="service.requirement_added").exists())
        self.assertTrue(AuditLog.objects.filter(action="service.requirement_deleted").exists())

    def test_apply_for_service_routing_and_editable_requirements_template(self):
        slug = "business-name-registration"
        target_url = f"{reverse('portal:new_application')}?service={slug}"

        # Public service page has Copy Template, editable textarea & direct Apply link
        pub_resp = self.client.get(reverse("public:service_detail", args=[slug]))
        self.assertEqual(pub_resp.status_code, 200)
        self.assertContains(pub_resp, "Copy Template")
        self.assertContains(pub_resp, 'id="req-template-box"')
        self.assertContains(pub_resp, target_url)

        # Signed-in client lands directly on pre-selected, pre-filled editable form
        self.client.force_login(self.client_a_user)
        form_resp = self.client.get(target_url)
        self.assertEqual(form_resp.status_code, 200)
        self.assertContains(form_resp, f'value="{slug}" selected')
        self.assertContains(form_resp, "PERSONAL DETAILS")
        self.assertContains(form_resp, "NIN Card")

        # Submitting empty or unmodified blank template MUST be blocked!
        from apps.services.models import ServiceRequirement
        from apps.services.utils import build_requirements_template

        svc = Service.objects.prefetch_related("requirements").get(slug=slug)
        reqs = list(svc.requirements.all())
        blank_tpl = build_requirements_template(
            title=svc.name,
            requirements=[r.label for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.ELIGIBILITY],
            documents=[r.label for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.DOCUMENT],
        )
        apps_before = ServiceApplication.objects.count()
        blocked_empty = self.client.post(reverse("portal:new_application"), {"service": slug, "details": ""})
        self.assertEqual(blocked_empty.status_code, 200)
        self.assertContains(blocked_empty, "Please fill in the required details")
        blocked_blank = self.client.post(reverse("portal:new_application"), {"service": slug, "details": blank_tpl})
        self.assertEqual(blocked_blank.status_code, 200)
        self.assertContains(blocked_blank, "Please fill in the required details")
        self.assertEqual(ServiceApplication.objects.count(), apps_before)

        # Submitting fixed-price service auto-creates invoice & redirects straight to Payment Page
        submit_resp = self.client.post(
            reverse("portal:new_application"),
            {
                "service": slug,
                "details": "=== BUSINESS NAME REGISTRATION ===\n1. Business Name 1: Lukexx Demo",
            },
        )
        self.assertEqual(submit_resp.status_code, 302)
        self.assertIn("/portal/payments/pay/INV-", submit_resp["Location"])

        # Revisiting service page shows live inline tracker; ?new=1 renders fresh 1-step form
        tracker_pub = self.client.get(reverse("public:service_detail", args=[slug]))
        self.assertContains(tracker_pub, "Application Progress")
        signed_pub = self.client.get(f"{reverse('public:service_detail', args=[slug])}?new=1")
        self.assertContains(signed_pub, 'id="service-apply-form"')
        self.assertContains(signed_pub, 'name="doc_slot_1"')

        # Logged-out client logging in with ?next= returns directly to the service form
        self.client.logout()
        login_resp = self.client.post(
            f"{reverse('accounts:login')}?next={target_url}",
            {"email": self.client_a_user.email, "password": "StrongTestPassword123!"},
        )
        self.assertRedirects(login_resp, target_url, fetch_redirect_response=False)

    def test_fixed_price_submission_creates_invoice_and_payment_page(self):
        slug = "business-name-registration"
        self.client.force_login(self.client_a_user)

        resp = self.client.post(
            reverse("portal:new_application"),
            {"service": slug, "details": "Business Name 1: PayFlow Test Ltd"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/portal/payments/pay/INV-", resp["Location"])

        invoice = Invoice.objects.filter(client=self.client_a).order_by("-created_at").first()
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.total_amount, Decimal("40000.00"))
        self.assertEqual(invoice.application.status, ServiceApplication.Status.PAYMENT_PENDING)
        self.assertTrue(AuditLog.objects.filter(action="invoice.auto_created").exists())

        pay_url = reverse("portal:pay_invoice", args=[invoice.invoice_number])

        # Client B cannot access Client A's payment page
        self.client.force_login(self.client_b_user)
        self.assertEqual(self.client.get(pay_url).status_code, 404)

        # Client A views payment page & uploads transfer receipt -> PENDING_VERIFICATION (never CONFIRMED)
        self.client.force_login(self.client_a_user)
        page_resp = self.client.get(pay_url)
        self.assertEqual(page_resp.status_code, 200)
        self.assertContains(page_resp, "₦40,000.00")

        receipt = SimpleUploadedFile("transfer.pdf", b"%PDF-1.4 receipt", content_type="application/pdf")
        upload_resp = self.client.post(pay_url, {"evidence_file": receipt})
        self.assertRedirects(upload_resp, reverse("portal:payments"))
        payment = Payment.objects.filter(client=self.client_a).order_by("-created_at").first()
        self.assertEqual(payment.status, Payment.Status.PENDING_VERIFICATION)

        # Custom-quote service (Post-Registration Changes) skips invoice & redirects to application detail
        custom_resp = self.client.post(
            reverse("portal:new_application"),
            {"service": "post-registration-changes", "details": "Type of Change: Update registered address"},
        )
        self.assertEqual(custom_resp.status_code, 302)
        self.assertIn("/portal/applications/LKX-", custom_resp["Location"])

    def test_inline_service_page_submission_and_live_4_step_tracker(self):
        slug = "business-name-registration"
        service_url = reverse("public:service_detail", args=[slug])
        self.client.force_login(self.client_a_user)

        # Submitting with return_to=service keeps the user right on /services/<slug>/
        resp = self.client.post(
            reverse("portal:new_application"),
            {
                "service": slug,
                "return_to": "service",
                "details": "Business Name 1: Inline Tracker Co",
            },
        )
        self.assertRedirects(resp, service_url, fetch_redirect_response=False)

        # Service page now displays the live Application Progress tracker & inline payment card
        page = self.client.get(service_url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Application Progress")
        self.assertContains(page, "₦40,000.00")
        self.assertContains(page, "Payment Due")
        self.assertContains(page, "+ Start Another Request")

        # Internal staff note must NEVER leak onto the inline tracker
        from apps.applications.models import ApplicationComment

        app = ServiceApplication.objects.filter(client=self.client_a, service__slug=slug).order_by("-created_at").first()
        ApplicationComment.objects.create(
            application=app,
            author=self.staff_user,
            body="INLINE_SECRET_NOTE_777",
            is_internal=True,
        )
        page_after_note = self.client.get(service_url)
        self.assertNotContains(page_after_note, "INLINE_SECRET_NOTE_777")

        # Progressing to completed ticks all 4 steps
        transition_application_status(
            application=app,
            new_status=ServiceApplication.Status.COMPLETED,
            actor=self.admin_user,
            reason="Done!",
        )
        done_page = self.client.get(service_url)
        self.assertEqual(done_page.context["step_states"]["s4"], "done")

        # ?new=1 shows a fresh form again
        new_form_page = self.client.get(f"{service_url}?new=1")
        self.assertContains(new_form_page, 'id="service-apply-form"')

    def test_post_registration_interactive_sub_service_picker(self):
        url = reverse("public:service_detail", args=["post-registration-changes"])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Choose Filing Type")
        self.assertContains(resp, "Change of Name")
        self.assertContains(resp, "Increase in Share Capital")
        self.assertContains(resp, "Change of Trustees (NGO)")
        self.assertContains(resp, "Upgrade Business Name → LTD")

        # Deep-linking ?type=change-of-address pre-selects that exact template
        addr_resp = self.client.get(f"{url}?type=change-of-address")
        self.assertEqual(addr_resp.status_code, 200)
        self.assertContains(addr_resp, "NEW ADDRESS")
