"""Phase 1 public website views (static preview data; CMS-backed in Phases 3-5)."""
from django.http import Http404
from django.shortcuts import render

from .catalog_data import (
    APPROVED_TESTIMONIALS,
    HOME_FAQS,
    HOW_IT_WORKS,
    JOURNEY_STAGES,
    SERVICE_CATEGORIES,
    get_service_by_slug,
)


def home_view(request):
    return render(
        request,
        "public/home.html",
        {
            "categories": SERVICE_CATEGORIES,
            "journey_stages": JOURNEY_STAGES,
            "how_it_works": HOW_IT_WORKS,
            "testimonials": APPROVED_TESTIMONIALS,
            "faqs": HOME_FAQS,
        },
    )


def about_view(request):
    return render(request, "public/about.html")


def services_view(request):
    query = (request.GET.get("q") or "").strip().lower()
    categories = SERVICE_CATEGORIES
    if query:
        filtered = []
        for cat in SERVICE_CATEGORIES:
            matching_services = [
                svc
                for svc in cat["services"]
                if query in svc["title"].lower()
                or query in svc["summary"].lower()
                or query in cat["title"].lower()
            ]
            if matching_services:
                filtered.append({**cat, "services": matching_services})
        categories = filtered
    return render(
        request,
        "public/services.html",
        {"categories": categories, "search_query": request.GET.get("q", "").strip()},
    )


def service_detail_view(request, slug: str):
    category, service = get_service_by_slug(slug)
    if not service:
        raise Http404("Service not found.")
    related = [s for s in category["services"] if s["slug"] != slug][:3]
    return render(
        request,
        "public/service_detail.html",
        {
            "category": category,
            "service": service,
            "related_services": related,
        },
    )


def business_growth_view(request):
    return render(
        request,
        "public/business_growth.html",
        {"journey_stages": JOURNEY_STAGES},
    )


def contact_view(request):
    submitted = False
    if request.method == "POST":
        # Phase 1 frontend preview: real submission storage/email wired in Phase 4.
        submitted = True
    return render(
        request,
        "public/contact.html",
        {
            "submitted": submitted,
            "selected_service": request.GET.get("service", ""),
            "mode": request.GET.get("mode", "contact"),
        },
    )


def privacy_view(request):
    return render(
        request,
        "public/legal_placeholder.html",
        {
            "page_title": "Privacy Policy",
            "doc_label": "Draft Notice — Final Legal Copy Pending Approval",
        },
    )


def terms_view(request):
    return render(
        request,
        "public/legal_placeholder.html",
        {
            "page_title": "Terms of Service",
            "doc_label": "Draft Notice — Final Legal Copy Pending Approval",
        },
    )
