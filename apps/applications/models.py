"""Application processing, status history, tasks, and notes models."""
import uuid
from django.conf import settings
from django.db import models


class ServiceApplication(models.Model):
    """Core client service application with unique reference number."""

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under Review"
        AWAITING_CLIENT_INFO = "awaiting_client_info", "Awaiting Client Information"
        PAYMENT_PENDING = "payment_pending", "Payment Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        ON_HOLD = "on_hold", "On Hold"
        COMPLETED = "completed", "Completed"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=40, unique=True)
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="applications",
    )
    business = models.ForeignKey(
        "businesses.BusinessProfile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="applications",
    )
    service = models.ForeignKey(
        "services.Service",
        on_delete=models.PROTECT,
        related_name="applications",
    )
    assigned_staff = models.ForeignKey(
        "clients.StaffProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_applications",
    )
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.SUBMITTED)
    submitted_data = models.JSONField(default=dict, blank=True)
    request_summary = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "applications_application"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["client", "status", "-created_at"]),
            models.Index(fields=["assigned_staff", "status"]),
            models.Index(fields=["reference_number"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference_number} — {self.service.name}"


class ApplicationStatusHistory(models.Model):
    """Immutable log of every application status transition."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        ServiceApplication,
        on_delete=models.PROTECT,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=30, blank=True)
    to_status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    reason = models.TextField(blank=True)
    client_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "applications_status_history"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.application.reference_number}: {self.from_status} -> {self.to_status}"


class ApplicationTask(models.Model):
    """Internal operational tasks associated with an application."""

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        ServiceApplication,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        "clients.StaffProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    priority = models.CharField(max_length=15, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "applications_task"
        ordering = ["status", "due_date", "-created_at"]
        indexes = [
            models.Index(fields=["assigned_to", "status", "due_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.application.reference_number})"


class ApplicationComment(models.Model):
    """Separates client-visible communication from internal staff notes."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        ServiceApplication,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField()
    is_internal = models.BooleanField(
        default=False,
        help_text="Internal staff notes must NEVER be displayed to clients.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "applications_comment"
        ordering = ["created_at"]

    def __str__(self) -> str:
        kind = "Internal" if self.is_internal else "Client"
        return f"[{kind}] {self.application.reference_number}"
