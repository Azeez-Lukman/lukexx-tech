"""Phase 2 Client Portal preview views (mock data only; wired to DB/auth in Phase 4)."""
from django.http import Http404
from django.shortcuts import render

from apps.content.catalog_data import SERVICE_CATEGORIES

from .mock_data import (
    MOCK_APPOINTMENTS,
    MOCK_APPLICATIONS,
    MOCK_BUSINESSES,
    MOCK_CLIENT,
    MOCK_DOCUMENTS,
    MOCK_INVOICES,
    MOCK_NOTIFICATIONS,
    MOCK_TICKETS,
)


def overview_view(request):
    return render(
        request,
        "client/overview.html",
        {
            "client": MOCK_CLIENT,
            "applications": MOCK_APPLICATIONS,
            "businesses": MOCK_BUSINESSES,
            "notifications": MOCK_NOTIFICATIONS,
        },
    )


def applications_view(request):
    return render(request, "client/applications.html", {"applications": MOCK_APPLICATIONS})


def application_detail_view(request, ref: str):
    app = next((a for a in MOCK_APPLICATIONS if a["ref"] == ref), None)
    if not app:
        raise Http404("Application not found.")
    return render(request, "client/application_detail.html", {"app": app})


def new_application_view(request):
    return render(
        request,
        "client/new_application.html",
        {"categories": SERVICE_CATEGORIES, "businesses": MOCK_BUSINESSES},
    )


def businesses_view(request):
    return render(request, "client/businesses.html", {"businesses": MOCK_BUSINESSES})


def business_detail_view(request, biz_id: str):
    business = next((b for b in MOCK_BUSINESSES if b["id"] == biz_id), None)
    if not business:
        raise Http404("Business not found.")
    return render(request, "client/business_detail.html", {"business": business})


def payments_view(request):
    return render(request, "client/payments.html", {"invoices": MOCK_INVOICES})


def documents_view(request):
    return render(request, "client/documents.html", {"documents": MOCK_DOCUMENTS})


def appointments_view(request):
    return render(request, "client/appointments.html", {"appointments": MOCK_APPOINTMENTS})


def support_view(request):
    return render(request, "client/support.html", {"tickets": MOCK_TICKETS})


def notifications_view(request):
    return render(request, "client/notifications.html", {"notifications": MOCK_NOTIFICATIONS})


def profile_view(request):
    return render(request, "client/profile.html", {"client": MOCK_CLIENT})
