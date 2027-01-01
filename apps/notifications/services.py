"""Centralised notification & email dispatch service.

Supports clean plain-text + optional HTML multipart emails (better deliverability).
Email failures are logged in EmailDeliveryRecord and NEVER roll back a core
business transaction.
"""
import logging
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

from .models import EmailDeliveryRecord, Notification

logger = logging.getLogger(__name__)


def notify_user(
    *,
    recipient,
    title: str,
    message: str,
    event_type: str,
    link_url: str = "",
    event_key: str = "",
    send_email: bool = True,
    html_message: str | None = None,
) -> Notification:
    """Create an in-platform notification (idempotent when event_key is supplied) and optionally email."""
    if event_key:
        existing = Notification.objects.filter(recipient=recipient, event_key=event_key).first()
        if existing:
            return existing

    notification = Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        link_url=link_url,
        event_key=event_key,
    )

    if send_email and getattr(recipient, "email", None):
        record = EmailDeliveryRecord.objects.create(
            recipient_email=recipient.email,
            subject=title,
            event_type=event_type,
            status=EmailDeliveryRecord.Status.PENDING,
            attempts=1,
        )
        try:
            email = EmailMultiAlternatives(
                subject=f"{title} — Lukexx Technology",
                body=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[recipient.email],
            )
            if html_message:
                email.attach_alternative(html_message, "text/html")
            email.send(fail_silently=False)
            record.status = EmailDeliveryRecord.Status.SENT
            record.sent_at = timezone.now()
            record.save(update_fields=["status", "sent_at"])
        except Exception as exc:
            logger.warning("Email delivery failed for event %s: %s", event_type, exc.__class__.__name__)
            record.status = EmailDeliveryRecord.Status.FAILED
            record.error_message = str(exc)[:500]
            record.save(update_fields=["status", "error_message"])

    return notification
