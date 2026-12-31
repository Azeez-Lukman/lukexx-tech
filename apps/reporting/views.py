"""Live database-backed Admin Dashboard views (strictly protected by @staff_required)."""
from django.shortcuts import render

from apps.accounts.permissions import staff_required
from apps.applications.models import ServiceApplication
from apps.appointments.models import Appointment
from apps.businesses.models import BusinessProfile
from apps.clients.models import ClientProfile
from apps.documents.models import Document
from apps.payments.models import Invoice
from apps.services.models import ServiceCategory
from apps.support.models import SupportTicket

from .services import get_admin_summary_metrics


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
    kpis = [
        {"label": "Registered Clients", "value": metrics["total_clients"], "hint": "Live database count"},
        {"label": "Active Applications", "value": metrics["active_applications"], "hint": "Excluding closed/completed"},
        {"label": "Pending Doc Reviews", "value": Document.objects.filter(review_status=Document.ReviewStatus.UPLOADED).count(), "hint": "Awaiting staff review"},
        {"label": "Open Support Tickets", "value": SupportTicket.objects.filter(status__in=["open", "in_progress"]).count(), "hint": "Requiring attention"},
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
        for a in ServiceApplication.objects.select_related("service", "business", "assigned_staff__user")[:10]
    ]
    return render(request, "admin_dashboard/overview.html", {"kpis": kpis, "applications": apps})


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
        {"title": c.name, "count": c.services.count()}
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
    return render(request, "admin_dashboard/payments.html", {"invoices": invoices})


@staff_required()
def documents_view(request):
    docs = [
        {
            "id": str(d.id),
            "name": d.title,
            "app_ref": d.application.reference_number if d.application else "General",
            "uploaded": d.created_at.strftime("%d %b %Y"),
            "status": d.get_review_status_display(),
            "tone": _tone(d.review_status),
        }
        for d in Document.objects.select_related("application")[:50]
    ]
    return render(request, "admin_dashboard/documents.html", {"documents": docs})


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
def settings_view(request):
    return render(request, "admin_dashboard/settings.html")
