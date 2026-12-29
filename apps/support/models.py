"""Support centre ticket & message models (internal notes strictly separated)."""
import uuid
from django.conf import settings
from django.db import models


class SupportTicket(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        AWAITING_CLIENT = "awaiting_client", "Awaiting Client"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=40, unique=True)
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="support_tickets",
    )
    application = models.ForeignKey(
        "applications.ServiceApplication",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_tickets",
    )
    assigned_staff = models.ForeignKey(
        "clients.StaffProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
    )
    subject = models.CharField(max_length=200)
    priority = models.CharField(max_length=15, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "support_ticket"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["client", "status"]),
            models.Index(fields=["assigned_staff", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference_number} — {self.subject}"


class SupportMessage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField()
    is_internal = models.BooleanField(
        default=False,
        help_text="Internal staff notes must NEVER be exposed to clients.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "support_message"
        ordering = ["created_at"]
