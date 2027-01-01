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


def _compute_step_states(status: str) -> dict[str, str]:
    """Map ServiceApplication.Status to the 4-step connected tracker (done/active/pending)."""
    if status in {"completed", "closed"}:
        return {"s1": "done", "s2": "done", "s3": "done", "s4": "done"}
    if status in {"in_progress", "awaiting_client_info", "on_hold"}:
        return {"s1": "done", "s2": "done", "s3": "active", "s4": "pending"}
    if status in {"under_review", "payment_pending", "submitted"}:
        return {"s1": "done", "s2": "active", "s3": "pending", "s4": "pending"}
    return {"s1": "active", "s2": "pending", "s3": "pending", "s4": "pending"}


def _status_tone(status: str) -> str:
    if status in {"completed", "paid", "confirmed", "approved", "resolved", "closed"}:
        return "success"
    if status in {"awaiting_client_info", "payment_pending", "pending_verification", "partially_paid", "on_hold"}:
        return "warning"
    if status in {"rejected", "failed", "cancelled"}:
        return "danger"
    if status in {"in_progress", "under_review", "open", "issued"}:
        return "info"
    return "neutral"


def service_detail_view(request, slug: str):
    from django.conf import settings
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

    import json
    raw_sub_services = (service or {}).get("sub_services") or []
    sub_services = []
    for sub in raw_sub_services:
        sub_services.append(
            {
                "slug": sub["slug"],
                "title": sub["title"],
                "summary": sub.get("summary", ""),
                "pricing_label": sub.get("pricing_label", "Consultation First"),
                "is_fixed_price": bool(sub.get("is_fixed_price", False)),
                "delivery_note": sub.get("delivery_note", ""),
                "documents": sub.get("documents", []),
                "template": build_requirements_template(
                    title=f"{service['title']} — {sub['title']}",
                    requirements=sub.get("requirements", []),
                    documents=sub.get("documents", []),
                ),
            }
        )

    selected_sub = None
    if sub_services:
        requested_sub = (request.GET.get("type") or "").strip()
        selected_sub = next((s for s in sub_services if s["slug"] == requested_sub), sub_services[0])
        requirements_template = selected_sub["template"]
        service = {
            **service,
            "documents": selected_sub["documents"],
            "pricing_label": selected_sub["pricing_label"],
            "is_fixed_price": selected_sub["is_fixed_price"],
            "delivery_note": selected_sub["delivery_note"] or service.get("delivery_note", ""),
        }
    else:
        requirements_template = build_requirements_template(
            title=service["title"],
            requirements=service.get("requirements", []),
            documents=service.get("documents", []),
        )

    user_businesses = []
    active_app = None
    active_invoice = None
    invoice_amount_display = ""
    pending_payment = None
    app_documents = []
    app_comments = []
    step_states = {"s1": "active", "s2": "pending", "s3": "pending", "s4": "pending"}
    show_new_form = request.GET.get("new") == "1"

    if request.user.is_authenticated and db_service:
        from apps.applications.models import ServiceApplication
        from apps.businesses.models import BusinessProfile
        from apps.clients.models import ClientProfile
        from apps.payments.models import Invoice, Payment

        profile = ClientProfile.objects.filter(user=request.user).first()
        if profile:
            user_businesses = [
                {"id": str(b.id), "name": b.business_name, "status": b.get_registration_status_display()}
                for b in BusinessProfile.objects.filter(client=profile)
            ]
            if not show_new_form:
                active_app = (
                    ServiceApplication.objects.filter(client=profile, service=db_service)
                    .exclude(status__in=[ServiceApplication.Status.CANCELLED, ServiceApplication.Status.REJECTED])
                    .order_by("-created_at")
                    .first()
                )
                if active_app:
                    step_states = _compute_step_states(active_app.status)
                    active_invoice = Invoice.objects.filter(application=active_app).order_by("-created_at").first()
                    if active_invoice:
                        sym = "₦" if active_invoice.currency == "NGN" else f"{active_invoice.currency} "
                        invoice_amount_display = f"{sym}{active_invoice.balance_due:,.2f}"
                    pending_payment = (
                        Payment.objects.filter(
                            client=profile,
                            status=Payment.Status.PENDING_VERIFICATION,
                        )
                        .order_by("-created_at")
                        .first()
                    )
                    app_documents = list(active_app.documents.all())
                    # CRITICAL: Never expose internal staff comments to clients
                    app_comments = list(active_app.comments.filter(is_internal=False).select_related("author"))

    bank_configured = bool(
        getattr(settings, "BANK_NAME", "")
        and getattr(settings, "BANK_ACCOUNT_NAME", "")
        and getattr(settings, "BANK_ACCOUNT_NUMBER", "")
    )

    step_labels = (category or {}).get("step_labels") or [
        "Fill & Submit",
        "We Review",
        "We Process",
        "Delivery",
    ]
    related = [s for s in category.get("services", []) if s["slug"] != slug][:3]
    return render(
        request,
        "public/service_detail.html",
        {
            "category": category,
            "service": service,
            "requirements_template": requirements_template,
            "sub_services": sub_services,
            "selected_sub_slug": selected_sub["slug"] if selected_sub else "",
            "sub_services_json": json.dumps(sub_services),
            "step_labels": step_labels,
            "user_businesses": user_businesses,
            "active_app": active_app,
            "active_app_tone": _status_tone(active_app.status) if active_app else "neutral",
            "active_invoice": active_invoice,
            "active_invoice_tone": _status_tone(active_invoice.status) if active_invoice else "neutral",
            "invoice_amount_display": invoice_amount_display,
            "pending_payment": pending_payment,
            "app_documents": app_documents,
            "app_comments": app_comments,
            "step_states": step_states,
            "bank_configured": bank_configured,
            "bank_name": getattr(settings, "BANK_NAME", ""),
            "bank_account_name": getattr(settings, "BANK_ACCOUNT_NAME", ""),
            "bank_account_number": getattr(settings, "BANK_ACCOUNT_NUMBER", ""),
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
