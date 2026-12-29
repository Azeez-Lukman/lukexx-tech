"""Idempotent compliance reminder job (only processes verified due dates)."""
from datetime import date
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.compliance.models import ComplianceRecord, ComplianceReminder
from apps.notifications.services import notify_user

REMINDER_OFFSETS_DAYS = (60, 30, 14, 7)


class Command(BaseCommand):
    help = "Send advance compliance reminders for verified due dates (e.g., CAC Annual Returns)."

    def handle(self, *args, **options):
        today = date.today()
        sent_count = 0

        records = ComplianceRecord.objects.select_related("business__client__user").filter(
            is_date_verified=True,
            status__in=[ComplianceRecord.Status.UPCOMING, ComplianceRecord.Status.OVERDUE],
        )

        for record in records:
            days_remaining = (record.due_date - today).days
            if days_remaining < 0 and record.status != ComplianceRecord.Status.OVERDUE:
                record.status = ComplianceRecord.Status.OVERDUE
                record.save(update_fields=["status", "updated_at"])

            for offset in REMINDER_OFFSETS_DAYS:
                if 0 <= days_remaining <= offset:
                    reminder, created = ComplianceReminder.objects.get_or_create(
                        record=record,
                        days_before=offset,
                    )
                    if created:
                        notify_user(
                            recipient=record.business.client.user,
                            title=f"Compliance reminder: {record.title}",
                            message=(
                                f"{record.business.business_name} has a verified compliance obligation "
                                f"({record.title}) due on {record.due_date:%d %b %Y} ({days_remaining} day(s) remaining)."
                            ),
                            event_type="compliance_reminder",
                            link_url=f"/portal/businesses/{record.business_id}/",
                            event_key=f"comp:{record.id}:{offset}",
                        )
                        reminder.sent_at = timezone.now()
                        reminder.save(update_fields=["sent_at"])
                        sent_count += 1

        self.stdout.write(self.style.SUCCESS(f"Processed compliance reminders (sent: {sent_count})."))
