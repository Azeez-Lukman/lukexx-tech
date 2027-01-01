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


def _format_public_price(db_service) -> tuple[str, bool]:
    from apps.services.models import Service

    if db_service.pricing_model == Service.PricingModel.FIXED and db_service.base_price is not None:
        symbol = "₦" if db_service.currency == "NGN" else f"{db_service.currency} "
        return f"{symbol}{db_service.base_price:,.2f}", True
    return db_service.get_pricing_model_display(), False


def service_detail_view(request, slug: str):
    from apps.services.models import Service, ServiceRequirement
    from apps.services.utils import build_requirements_template

    category, service = get_service_by_slug(slug)
    db_service = (
        Service.objects.select_related("category")
        .prefetch_related("requirements")
        .filter(slug=slug, is_active=True)
        .first()
    )

    if not service and not db_service:
        raise Http404("Service not found.")

    if db_service:
        price_label, is_fixed_price = _format_public_price(db_service)
        reqs = list(db_service.requirements.all())
        db_elig = [r.label for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.ELIGIBILITY]
        db_docs = [r.label for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.DOCUMENT]

        if not category:
            category = {
                "slug": db_service.category.slug,
                "title": db_service.category.name,
                "short_title": db_service.category.name,
                "notice": db_service.category.clarification_notice,
                "services": [],
            }

        service = {
            **(service or {}),
            "slug": db_service.slug,
            "title": db_service.name,
            "summary": db_service.summary or (service or {}).get("summary", ""),
            "description": db_service.description or (service or {}).get("description", ""),
            "pricing_label": price_label,
            "is_fixed_price": is_fixed_price,
            "delivery_note": db_service.expected_delivery_note,
            "requirements": db_elig if db_elig else (service or {}).get("requirements", []),
            "documents": db_docs if db_docs else (service or {}).get("documents", []),
            "benefits": (service or {}).get("benefits", []),
        }

    requirements_template = build_requirements_template(
        title=service["title"],
        requirements=service.get("requirements", []),
        documents=service.get("documents", []),
    )
    user_businesses = []
    if request.user.is_authenticated:
        from apps.businesses.models import BusinessProfile
        from apps.clients.models import ClientProfile

        profile = ClientProfile.objects.filter(user=request.user).first()
        if profile:
            user_businesses = [
                {"id": str(b.id), "name": b.business_name, "status": b.get_registration_status_display()}
                for b in BusinessProfile.objects.filter(client=profile)
            ]

    related = [s for s in category.get("services", []) if s["slug"] != slug][:3]
    return render(
        request,
        "public/service_detail.html",
        {
            "category": category,
            "service": service,
            "requirements_template": requirements_template,
            "user_businesses": user_businesses,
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
