"""Application processing & status lifecycle services."""
import uuid
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.notifications.services import notify_user

from .models import ApplicationStatusHistory, ServiceApplication

_EXPLANATION_REQUIRED_STATUSES = {
    ServiceApplication.Status.AWAITING_CLIENT_INFO,
    ServiceApplication.Status.REJECTED,
}


def generate_application_reference() -> str:
    year = timezone.now().year
    token = uuid.uuid4().hex[:6].upper()
    return f"LKX-{year}-{token}"


@transaction.atomic
def submit_application(
    *,
    client,
    service,
    business=None,
    request_summary: str = "",
    submitted_data: dict | None = None,
    actor=None,
    request=None,
) -> ServiceApplication:
    if business is not None and business.client_id != client.id:
        raise ValidationError("Selected business profile does not belong to this client.")

    app = ServiceApplication.objects.create(
        reference_number=generate_application_reference(),
        client=client,
        business=business,
        service=service,
        status=ServiceApplication.Status.SUBMITTED,
        request_summary=request_summary.strip(),
        submitted_data=submitted_data or {},
    )
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status="",
        to_status=ServiceApplication.Status.SUBMITTED,
        changed_by=actor or client.user,
        reason="Application submitted.",
        client_visible=True,
    )
    notify_user(
        recipient=client.user,
        title=f"Application received: {app.reference_number}",
        message=f"Your request for {service.name} has been submitted with reference {app.reference_number}.",
        event_type="application_submitted",
        link_url=f"/portal/applications/{app.reference_number}/",
        event_key=f"app_submit:{app.id}",
    )
    log_audit_event(
        action="application.submitted",
        entity_type="ServiceApplication",
        entity_id=str(app.id),
        actor=actor or client.user,
        request=request,
        metadata={"reference_number": app.reference_number, "service": service.slug},
    )
    return app


@transaction.atomic
def transition_application_status(
    *,
    application: ServiceApplication,
    new_status: str,
    actor,
    reason: str = "",
    client_visible: bool = True,
    request=None,
) -> ServiceApplication:
    valid_statuses = {choice[0] for choice in ServiceApplication.Status.choices}
    if new_status not in valid_statuses:
        raise ValidationError(f"Invalid application status: {new_status}")

    if new_status in _EXPLANATION_REQUIRED_STATUSES and not reason.strip():
        raise ValidationError("A clear client-facing explanation is required for this status.")

    previous_status = application.status
    if previous_status == new_status:
        return application

    application.status = new_status
    update_fields = ["status", "updated_at"]
    if new_status == ServiceApplication.Status.COMPLETED:
        application.completed_at = timezone.now()
        update_fields.append("completed_at")
    application.save(update_fields=update_fields)

    ApplicationStatusHistory.objects.create(
        application=application,
        from_status=previous_status,
        to_status=new_status,
        changed_by=actor,
        reason=reason.strip(),
        client_visible=client_visible,
    )

    if client_visible:
        status_label = dict(ServiceApplication.Status.choices)[new_status]
        notify_user(
            recipient=application.client.user,
            title=f"Update on {application.reference_number}: {status_label}",
            message=f"Status updated to {status_label}." + (f"\n\nNote: {reason.strip()}" if reason.strip() else ""),
            event_type="application_status_changed",
            link_url=f"/portal/applications/{application.reference_number}/",
        )

    log_audit_event(
        action="application.status_changed",
        entity_type="ServiceApplication",
        entity_id=str(application.id),
        actor=actor,
        request=request,
        metadata={"ref": application.reference_number, "from": previous_status, "to": new_status},
    )
    return application
