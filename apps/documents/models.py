"""Secure document management models (stored in private MEDIA_ROOT, never public URLs)."""
import uuid
from django.conf import settings
from django.db import models


def private_document_upload_path(instance, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    client_id = getattr(instance, "client_id", None) or instance.document.client_id
    return f"documents/{client_id}/{uuid.uuid4().hex}.{ext}"


class Document(models.Model):
    class ReviewStatus(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        UNDER_REVIEW = "under_review", "Under Review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        ADDITIONAL_INFO_REQUIRED = "additional_info_required", "Additional Information Required"

    class SensitivityLevel(models.TextChoices):
        STANDARD = "standard", "Standard"
        RESTRICTED = "restricted", "Restricted"
        IDENTITY_SENSITIVE = "identity_sensitive", "Sensitive Identity / NIN"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="documents",
    )
    application = models.ForeignKey(
        "applications.ServiceApplication",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="documents",
    )
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=private_document_upload_path)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField(default=0)
    content_type = models.CharField(max_length=120, blank=True)
    is_deliverable = models.BooleanField(default=False)
    sensitivity_level = models.CharField(
        max_length=25,
        choices=SensitivityLevel.choices,
        default=SensitivityLevel.STANDARD,
    )
    review_status = models.CharField(
        max_length=30,
        choices=ReviewStatus.choices,
        default=ReviewStatus.UPLOADED,
    )
    rejection_reason = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_documents",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "documents_document"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["application", "review_status"]),
            models.Index(fields=["client", "sensitivity_level"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_review_status_display()})"


class DocumentReview(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=30, choices=Document.ReviewStatus.choices)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "documents_review"
        ordering = ["-created_at"]


class DocumentAccessRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="access_logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30)  # view, download, upload, delete
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "documents_access_record"
        ordering = ["-created_at"]


class DocumentVersion(models.Model):
    """Preserves file version history whenever a rejected document is replaced."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    file = models.FileField(upload_to=private_document_upload_path)
    version_number = models.PositiveSmallIntegerField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "documents_version"
        constraints = [
            models.UniqueConstraint(
                fields=["document", "version_number"],
                name="uq_document_version_number",
            ),
        ]
        ordering = ["-version_number"]
