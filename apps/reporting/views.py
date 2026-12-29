"""Phase 2 Admin Dashboard preview views (mock data only; RBAC & DB wired in Phase 4)."""
from django.shortcuts import render

from apps.clients.mock_data import (
    MOCK_ADMIN_KPIS,
    MOCK_APPOINTMENTS,
    MOCK_APPLICATIONS,
    MOCK_BUSINESSES,
    MOCK_CLIENT,
    MOCK_DOCUMENTS,
    MOCK_INVOICES,
    MOCK_TICKETS,
)
from apps.content.catalog_data import SERVICE_CATEGORIES


def overview_view(request):
    return render(
        request,
        "admin_dashboard/overview.html",
        {"kpis": MOCK_ADMIN_KPIS, "applications": MOCK_APPLICATIONS},
    )


def clients_view(request):
    return render(request, "admin_dashboard/clients.html", {"client": MOCK_CLIENT})


def services_view(request):
    return render(request, "admin_dashboard/services.html", {"categories": SERVICE_CATEGORIES})


def applications_view(request):
    return render(request, "admin_dashboard/applications.html", {"applications": MOCK_APPLICATIONS})


def businesses_view(request):
    return render(request, "admin_dashboard/businesses.html", {"businesses": MOCK_BUSINESSES})


def payments_view(request):
    return render(request, "admin_dashboard/payments.html", {"invoices": MOCK_INVOICES})


def documents_view(request):
    return render(request, "admin_dashboard/documents.html", {"documents": MOCK_DOCUMENTS})


def tasks_view(request):
    return render(request, "admin_dashboard/tasks.html", {"appointments": MOCK_APPOINTMENTS})


def support_view(request):
    return render(request, "admin_dashboard/support.html", {"tickets": MOCK_TICKETS})


def content_view(request):
    return render(request, "admin_dashboard/content.html")


def reports_view(request):
    return render(request, "admin_dashboard/reports.html")


def settings_view(request):
    return render(request, "admin_dashboard/settings.html")
