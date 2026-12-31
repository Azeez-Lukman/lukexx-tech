"""Live database-backed Admin Dashboard views (strictly protected by @staff_required)."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.permissions import staff_required
from apps.applications.models import ApplicationComment, ServiceApplication
from apps.applications.services import transition_application_status
from apps.appointments.models import Appointment
from apps.businesses.models import BusinessProfile
from apps.clients.models import ClientProfile, StaffProfile
from apps.documents.models import Document
from apps.documents.services import review_document
from apps.payments.models import Invoice, Payment
from apps.payments.services import verify_manual_payment
from apps.services.models import ServiceCategory
from apps.support.models import SupportTicket

from .services import export_rows_to_csv, get_admin_summary_metrics


def _tone(status: str) -> str:
    if status in {"completed", "paid", "confirmed", "approved", "registered", "resolved", "closed"}:
        return "success"
    if status in {"awaiting_client_info", "payment_pending", "pending_verification", "partially_paid", "proposed", "requested", "on_hold"}:
        return "warning"
    if status in {"rejected", "failed", "cancelled", "overdue"}:
        return "danger"
    if status in {"in_progress", "under_review", "open", "issued"}:
        return "info"
    return "neutral"


@staff_required()
def overview_view(request):
    metrics = get_admin_summary_metrics()
    pending_docs = Document.objects.filter(review_status=Document.ReviewStatus.UPLOADED).count()
    pending_payments = Payment.objects.filter(status=Payment.Status.PENDING_VERIFICATION).count()
    open_tickets = SupportTicket.objects.filter(status__in=["open", "in_progress"]).count()

    kpis = [
        {"label": "Registered Clients", "value": metrics["total_clients"], "icon": "users", "url": "manage:clients", "tone": "blue"},
        {"label": "Active Applications", "value": metrics["active_applications"], "icon": "clipboard-list", "url": "manage:applications", "tone": "gold"},
        {"label": "Pending Doc Reviews", "value": pending_docs, "icon": "file-check-2", "url": "manage:documents", "tone": "amber"},
        {"label": "Open Support Tickets", "value": open_tickets, "icon": "message-square-text", "url": "manage:support", "tone": "green"},
    ]
    apps = [
        {
            "ref": a.reference_number,
            "service": a.service.name,
            "business": a.business.business_name if a.business else "Personal",
            "assigned_staff": a.assigned_staff.user.full_name if a.assigned_staff else "Unassigned",
            "status": a.get_status_display(),
            "tone": _tone(a.status),
        }
        for a in ServiceApplication.objects.select_related("service", "business", "assigned_staff__user")[:8]
    ]
    return render(
        request,
        "admin_dashboard/overview.html",
        {
            "kpis": kpis,
            "applications": apps,
            "pending_docs": pending_docs,
            "pending_payments": pending_payments,
            "open_tickets": open_tickets,
        },
    )


@staff_required()
def clients_view(request):
    q = (request.GET.get("q") or "").strip()
    qs = ClientProfile.objects.select_related("user")
    if q:
        qs = qs.filter(user__full_name__icontains=q) | qs.filter(user__email__icontains=q)
    return render(request, "admin_dashboard/clients.html", {"clients": qs[:50], "query": q})


@staff_required()
def services_view(request):
    categories = [
        {"title": c.name, "slug": c.slug, "count": c.services.count()}
        for c in ServiceCategory.objects.prefetch_related("services")
    ]
    return render(request, "admin_dashboard/services.html", {"categories": categories})


@staff_required()
def applications_view(request):
    apps = [
        {
            "ref": a.reference_number,
            "service": a.service.name,
            "business": a.business.business_name if a.business else "Personal",
            "assigned_staff": a.assigned_staff.user.full_name if a.assigned_staff else "Unassigned",
            "status": a.get_status_display(),
            "tone": _tone(a.status),
        }
        for a in ServiceApplication.objects.select_related("service", "business", "assigned_staff__user")[:50]
    ]
    return render(request, "admin_dashboard/applications.html", {"applications": apps})


@staff_required()
def application_process_view(request, ref: str):
    app_obj = get_object_or_404(
        ServiceApplication.objects.select_related("client__user", "service", "business", "assigned_staff__user"),
        reference_number=ref,
    )

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_status":
            new_status = request.POST.get("status", "")
            reason = (request.POST.get("reason") or "").strip()
            staff_id = request.POST.get("assigned_staff") or None
            if staff_id:
                app_obj.assigned_staff = StaffProfile.objects.filter(id=staff_id).first()
                app_obj.save(update_fields=["assigned_staff", "updated_at"])
            try:
                transition_application_status(
                    application=app_obj,
                    new_status=new_status,
                    actor=request.user,
                    reason=reason,
                    client_visible=True,
                    request=request,
                )
                messages.success(request, f"Application {app_obj.reference_number} updated.")
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            return redirect("manage:application_process", ref=app_obj.reference_number)

        if action == "add_comment":
            body = (request.POST.get("body") or "").strip()
            is_internal = request.POST.get("visibility") == "internal"
            if body:
                ApplicationComment.objects.create(
                    application=app_obj,
                    author=request.user,
                    body=body,
                    is_internal=is_internal,
                )
                messages.success(request, "Note added." if is_internal else "Client-visible update posted.")
            return redirect("manage:application_process", ref=app_obj.reference_number)

    return render(
        request,
        "admin_dashboard/application_process.html",
        {
            "app": app_obj,
            "tone": _tone(app_obj.status),
            "status_choices": ServiceApplication.Status.choices,
            "staff_list": StaffProfile.objects.select_related("user"),
            "history": app_obj.status_history.select_related("changed_by"),
            "comments": app_obj.comments.select_related("author"),
        },
    )


@staff_required()
def businesses_view(request):
    businesses = [
        {
            "name": b.business_name,
            "cac_number": b.cac_number or "Proposed / Unregistered",
            "stage": b.get_journey_stage_display(),
            "status": b.get_registration_status_display(),
            "status_tone": _tone(b.registration_status),
        }
        for b in BusinessProfile.objects.all()[:50]
    ]
    return render(request, "admin_dashboard/businesses.html", {"businesses": businesses})


@staff_required()
def payments_view(request):
    pending_payments = Payment.objects.filter(
        status=Payment.Status.PENDING_VERIFICATION
    ).select_related("client__user")
    invoices = [
        {
            "number": inv.invoice_number,
            "service": inv.application.service.name if inv.application else "General",
            "total": f"{inv.currency} {inv.total_amount:,.2f}",
            "balance": f"{inv.currency} {inv.balance_due:,.2f}",
            "status": inv.get_status_display(),
            "tone": _tone(inv.status),
        }
        for inv in Invoice.objects.select_related("application__service")[:50]
    ]
    return render(
        request,
        "admin_dashboard/payments.html",
        {"pending_payments": pending_payments, "invoices": invoices},
    )


@require_POST
@staff_required("payments.verify_payments")
def payment_verify_view(request, payment_id):
    payment = get_object_or_404(Payment.objects.select_related("client__user"), id=payment_id)
    approve = request.POST.get("decision") == "approve"
    note = (request.POST.get("note") or "").strip()
    try:
        verify_manual_payment(
            payment=payment,
            invoice=None,
            staff_user=request.user,
            approve=approve,
            note=note,
            request=request,
        )
        messages.success(request, f"Payment {payment.transaction_reference} {'confirmed' if approve else 'rejected'}.")
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, str(exc))
    return redirect("manage:payments")


@staff_required()
def documents_view(request):
    docs = [
        {
            "id": str(d.id),
            "name": d.title,
            "app_ref": d.application.reference_number if d.application else "General",
            "uploaded": d.created_at.strftime("%d %b %Y"),
            "status": d.get_review_status_display(),
            "raw_status": d.review_status,
            "tone": _tone(d.review_status),
            "reason": d.rejection_reason,
        }
        for d in Document.objects.select_related("application")[:50]
    ]
    return render(request, "admin_dashboard/documents.html", {"documents": docs})


@require_POST
@staff_required()
def document_review_view(request, document_id):
    doc = get_object_or_404(Document.objects.select_related("client__user"), id=document_id)
    decision = request.POST.get("decision", "")
    notes = (request.POST.get("notes") or "").strip()
    try:
        review_document(document=doc, reviewer=request.user, decision=decision, notes=notes, request=request)
        messages.success(request, f"Document '{doc.title}' marked {doc.get_review_status_display()}.")
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    return redirect("manage:documents")


@staff_required()
def tasks_view(request):
    appts = [
        {
            "type": a.appointment_type.name,
            "date": a.start_datetime.strftime("%d %b %Y"),
            "time": a.start_datetime.strftime("%H:%M"),
            "staff": a.staff.user.full_name if a.staff else "Unassigned",
        }
        for a in Appointment.objects.select_related("appointment_type", "staff__user")[:20]
    ]
    return render(request, "admin_dashboard/tasks.html", {"appointments": appts})


@staff_required()
def support_view(request):
    tickets = [
        {
            "ref": t.reference_number,
            "subject": t.subject,
            "status": t.get_status_display(),
            "tone": _tone(t.status),
            "updated": t.updated_at.strftime("%d %b %Y"),
        }
        for t in SupportTicket.objects.all()[:50]
    ]
    return render(request, "admin_dashboard/support.html", {"tickets": tickets})


@staff_required()
def content_view(request):
    return render(request, "admin_dashboard/content.html")


@staff_required()
def reports_view(request):
    return render(request, "admin_dashboard/reports.html", {"metrics": get_admin_summary_metrics()})


@staff_required()
def export_report_csv(request, report_kind: str):
    if report_kind == "clients":
        rows = [
            [c.user.full_name, c.user.email, c.user.phone_number, c.created_at.strftime("%Y-%m-%d")]
            for c in ClientProfile.objects.select_related("user")
        ]
        return export_rows_to_csv(
            filename="lukexx-clients.csv",
            headers=["Full Name", "Email", "Phone", "Joined"],
            rows=rows,
        )
    rows = [
        [a.reference_number, a.service.name, a.client.user.email, a.get_status_display(), a.created_at.strftime("%Y-%m-%d")]
        for a in ServiceApplication.objects.select_related("service", "client__user")
    ]
    return export_rows_to_csv(
        filename="lukexx-applications.csv",
        headers=["Reference", "Service", "Client Email", "Status", "Submitted"],
        rows=rows,
    )


@staff_required()
def settings_view(request):
    return render(request, "admin_dashboard/settings.html")
