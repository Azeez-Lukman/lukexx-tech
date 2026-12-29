"""Secure private document upload validation, review, and access control services."""
import os
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.accounts.models import User
from apps.audit.services import log_audit_event
from apps.notifications.services import notify_user

from .models import Document, DocumentAccessRecord, DocumentReview

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".docx", ".doc"}


def validate_uploaded_file(uploaded_file) -> None:
    max_bytes = getattr(settings, "MAX_UPLOAD_SIZE_MB", 10) * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(
            f"File exceeds the maximum allowed size of {getattr(settings, 'MAX_UPLOAD_SIZE_MB', 10)} MB."
        )
    _, ext = os.path.splitext(uploaded_file.name or "")
    if ext.lower() not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            "Unsupported file type. Allowed formats: PDF, JPG, PNG, DOC, DOCX."
        )


def user_can_access_document(user, document: Document) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.role == User.Role.SUPER_ADMIN:
        return True
    if user.role == User.Role.CLIENT:
        return document.client.user_id == user.id
    if user.role == User.Role.STAFF:
        if document.sensitivity_level == Document.SensitivityLevel.IDENTITY_SENSITIVE:
            return user.has_perm("documents.view_sensitive_documents")
        return user.has_perm("documents.view_document")
    return False


@transaction.atomic
def review_document(
    *,
    document: Document,
    reviewer,
    decision: str,
    notes: str = "",
    request=None,
) -> Document:
    if decision not in {
        Document.ReviewStatus.APPROVED,
        Document.ReviewStatus.REJECTED,
        Document.ReviewStatus.ADDITIONAL_INFO_REQUIRED,
    }:
        raise ValidationError("Invalid document review decision.")
    if decision == Document.ReviewStatus.REJECTED and not notes.strip():
        raise ValidationError("Please provide a clear reason when rejecting a document.")

    document.review_status = decision
    document.rejection_reason = notes.strip() if decision == Document.ReviewStatus.REJECTED else ""
    document.save(update_fields=["review_status", "rejection_reason", "updated_at"])

    DocumentReview.objects.create(
        document=document,
        reviewer=reviewer,
        decision=decision,
        notes=notes.strip(),
    )
    notify_user(
        recipient=document.client.user,
        title=f"Document {document.get_review_status_display()}: {document.title}",
        message=(
            f"Your document '{document.title}' has been marked {document.get_review_status_display()}."
            + (f"\n\nReason: {notes.strip()}" if notes.strip() else "")
        ),
        event_type="document_reviewed",
        link_url="/portal/documents/",
    )
    log_audit_event(
        action="document.reviewed",
        entity_type="Document",
        entity_id=str(document.id),
        actor=reviewer,
        request=request,
        metadata={"decision": decision, "sensitivity": document.sensitivity_level},
    )
    return document


def record_document_access(*, document: Document, actor, action: str, request=None) -> None:
    if not user_can_access_document(actor, document):
        raise PermissionDenied("You are not authorised to access this document.")
    ip_address = None
    if request is not None:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip_address = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    DocumentAccessRecord.objects.create(
        document=document,
        actor=actor,
        action=action,
        ip_address=ip_address or None,
    )
    if document.sensitivity_level == Document.SensitivityLevel.IDENTITY_SENSITIVE:
        log_audit_event(
            action=f"document.sensitive_{action}",
            entity_type="Document",
            entity_id=str(document.id),
            actor=actor,
            request=request,
        )
