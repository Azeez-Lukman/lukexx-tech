"""Business compliance & reminder models (CAC annual returns first)."""
import uuid
from django.conf import settings
from django.db import models


class ComplianceRecord(models.Model):
    class Category(models.TextChoices):
        CAC_ANNUAL_RETURNS = "cac_annual_returns", "CAC Annual Returns"
        OTHER = "other", "Other Compliance"

    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        OVERDUE = "overdue", "Overdue"
        FILED = "filed", "Filed / Completed"
        NOT_APPLICABLE = "not_applicable", "Not Applicable"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.BusinessProfile",
        on_delete=models.PROTECT,
        related_name="compliance_records",
    )
    category = models.CharField(max_length=40, choices=Category.choices, default=Category.CAC_ANNUAL_RETURNS)
    title = models.CharField(max_length=200)
    period_label = models.CharField(max_length=60, blank=True)
    due_date = models.DateField(help_text="Must be based on verified business records.")
    is_date_verified = models.BooleanField(default=False)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.UPCOMING)
    filed_at = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "compliance_record"
        ordering = ["due_date"]
        indexes = [
            models.Index(fields=["due_date", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.business.business_name} — {self.title}"


class ComplianceReminder(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    record = models.ForeignKey(ComplianceRecord, on_delete=models.CASCADE, related_name="reminders")
    days_before = models.PositiveSmallIntegerField()
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "compliance_reminder"
        constraints = [
            models.UniqueConstraint(fields=["record", "days_before"], name="uq_compliance_reminder_offset"),
        ]


class ComplianceActivity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    record = models.ForeignKey(ComplianceRecord, on_delete=models.CASCADE, related_name="activities")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    summary = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "compliance_activity"
        ordering = ["-created_at"]
