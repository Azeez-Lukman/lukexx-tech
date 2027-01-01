"""Live database-backed Admin Dashboard views (strictly protected by @staff_required)."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from apps.accounts.permissions import staff_required
from apps.applications.models import ApplicationComment, ServiceApplication
from apps.applications.services import transition_application_status
from apps.appointments.models import Appointment
from apps.audit.services import log_audit_event
from apps.businesses.models import BusinessProfile
from apps.clients.models import ClientProfile, StaffProfile
from apps.content.models import FAQ, Announcement, BlogPost, Page, PublishStatus, Testimonial
from apps.documents.models import Document
from apps.documents.services import review_document
from apps.notifications.services import notify_user
from apps.payments.models import Invoice, Payment
from apps.payments.services import verify_manual_payment
from apps.services.models import Service, ServiceCategory, ServiceRequirement
from apps.support.models import SupportMessage, SupportTicket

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


def _format_price_tag(service: Service) -> str:
    if service.pricing_model == Service.PricingModel.FIXED and service.base_price is not None:
        symbol = "₦" if service.currency == "NGN" else f"{service.currency} "
        return f"{symbol}{service.base_price:,.2f}"
    return service.get_pricing_model_display()


@staff_required()
def services_view(request):
    from decimal import Decimal, InvalidOperation

    if request.method == "POST":
        action = (request.POST.get("action") or "").strip()
        if action == "create_service":
            category_id = request.POST.get("category")
            name = (request.POST.get("name") or "").strip()
            slug = slugify((request.POST.get("slug") or name).strip())
            summary = (request.POST.get("summary") or "").strip()
            description = (request.POST.get("description") or summary or name).strip()
            pricing_model = (request.POST.get("pricing_model") or Service.PricingModel.CONSULTATION_FIRST).strip()
            raw_price = (request.POST.get("base_price") or "").strip()
            currency = (request.POST.get("currency") or "NGN").strip().upper()[:3]
            delivery = (request.POST.get("expected_delivery_note") or "").strip()

            category = ServiceCategory.objects.filter(id=category_id).first()
            if not category or not name or not slug:
                messages.error(request, "Category, service name and slug are required.")
                return redirect("manage:services")
            if Service.objects.filter(slug=slug).exists():
                messages.error(request, f"A service with slug '{slug}' already exists.")
                return redirect("manage:services")

            base_price = None
            if raw_price:
                try:
                    base_price = Decimal(raw_price)
                    if base_price < 0:
                        raise InvalidOperation
                except InvalidOperation:
                    messages.error(request, "Base price must be a valid non-negative number.")
                    return redirect("manage:services")

            if pricing_model not in dict(Service.PricingModel.choices):
                pricing_model = Service.PricingModel.CONSULTATION_FIRST

            svc = Service.objects.create(
                category=category,
                name=name,
                slug=slug,
                summary=summary,
                description=description,
                pricing_model=pricing_model,
                base_price=base_price,
                currency=currency or "NGN",
                expected_delivery_note=delivery,
                is_active=True,
            )
            log_audit_event(
                action="service.created",
                entity_type="Service",
                entity_id=svc.id,
                actor=request.user,
                request=request,
                metadata={"slug": svc.slug, "pricing_model": svc.pricing_model},
            )
            messages.success(request, f"Service '{svc.name}' created. You can now add its requirements and documents.")
            return redirect("manage:service_edit", slug=svc.slug)

    cat_filter = (request.GET.get("category") or "all").strip()
    all_categories = list(ServiceCategory.objects.prefetch_related("services__requirements"))

    categories_payload = []
    for c in all_categories:
        if cat_filter != "all" and c.slug != cat_filter:
            continue
        services_list = []
        for s in c.services.all():
            reqs = list(s.requirements.all())
            elig_count = sum(1 for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.ELIGIBILITY)
            doc_count = sum(1 for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.DOCUMENT)
            services_list.append(
                {
                    "obj": s,
                    "price_tag": _format_price_tag(s),
                    "is_priced": s.pricing_model == Service.PricingModel.FIXED and s.base_price is not None,
                    "elig_count": elig_count,
                    "doc_count": doc_count,
                }
            )
        categories_payload.append({"obj": c, "services": services_list})

    return render(
        request,
        "admin_dashboard/services.html",
        {
            "categories": categories_payload,
            "all_categories": all_categories,
            "cat_filter": cat_filter,
            "pricing_choices": Service.PricingModel.choices,
        },
    )


@staff_required()
def service_edit_view(request, slug: str):
    from decimal import Decimal, InvalidOperation

    service = get_object_or_404(Service.objects.select_related("category"), slug=slug)

    if request.method == "POST":
        action = (request.POST.get("action") or "save_service").strip()

        if action == "save_service":
            name = (request.POST.get("name") or "").strip()
            category_id = request.POST.get("category")
            summary = (request.POST.get("summary") or "").strip()
            description = (request.POST.get("description") or "").strip()
            pricing_model = (request.POST.get("pricing_model") or service.pricing_model).strip()
            raw_price = (request.POST.get("base_price") or "").strip()
            currency = (request.POST.get("currency") or "NGN").strip().upper()[:3]
            delivery = (request.POST.get("expected_delivery_note") or "").strip()
            requires_biz = request.POST.get("requires_business_profile") == "1"
            is_active = request.POST.get("is_active") == "1"
            try:
                display_order = max(0, int(request.POST.get("display_order") or 0))
            except ValueError:
                display_order = service.display_order

            if not name:
                messages.error(request, "Service name is required.")
                return redirect("manage:service_edit", slug=service.slug)

            base_price = None
            if raw_price:
                try:
                    base_price = Decimal(raw_price)
                    if base_price < 0:
                        raise InvalidOperation
                except InvalidOperation:
                    messages.error(request, "Base price must be a valid non-negative number.")
                    return redirect("manage:service_edit", slug=service.slug)

            if pricing_model == Service.PricingModel.FIXED and base_price is None:
                messages.error(request, "Enter a base price when using Fixed Pricing.")
                return redirect("manage:service_edit", slug=service.slug)

            category = ServiceCategory.objects.filter(id=category_id).first() or service.category
            service.category = category
            service.name = name
            service.summary = summary
            service.description = description
            service.pricing_model = pricing_model if pricing_model in dict(Service.PricingModel.choices) else service.pricing_model
            service.base_price = base_price
            service.currency = currency or "NGN"
            service.expected_delivery_note = delivery
            service.requires_business_profile = requires_biz
            service.is_active = is_active
            service.display_order = display_order
            service.save()

            log_audit_event(
                action="service.updated",
                entity_type="Service",
                entity_id=service.id,
                actor=request.user,
                request=request,
                metadata={
                    "slug": service.slug,
                    "pricing_model": service.pricing_model,
                    "base_price": str(service.base_price) if service.base_price is not None else None,
                    "is_active": service.is_active,
                },
            )
            messages.success(request, f"Saved changes for '{service.name}'.")
            return redirect("manage:service_edit", slug=service.slug)

        if action == "add_requirement":
            req_type = (request.POST.get("requirement_type") or ServiceRequirement.RequirementType.ELIGIBILITY).strip()
            if req_type not in dict(ServiceRequirement.RequirementType.choices):
                req_type = ServiceRequirement.RequirementType.ELIGIBILITY
            label = (request.POST.get("label") or "").strip()
            req_desc = (request.POST.get("description") or "").strip()
            is_mandatory = request.POST.get("is_mandatory") == "1"
            try:
                order = max(0, int(request.POST.get("display_order") or 0))
            except ValueError:
                order = 0

            if not label:
                messages.error(request, "Requirement label is required.")
                return redirect("manage:service_edit", slug=service.slug)

            req = ServiceRequirement.objects.create(
                service=service,
                requirement_type=req_type,
                label=label,
                description=req_desc,
                is_mandatory=is_mandatory,
                display_order=order,
            )
            log_audit_event(
                action="service.requirement_added",
                entity_type="ServiceRequirement",
                entity_id=req.id,
                actor=request.user,
                request=request,
                metadata={"service_slug": service.slug, "type": req.requirement_type},
            )
            messages.success(request, "Requirement added.")
            return redirect("manage:service_edit", slug=service.slug)

        if action == "delete_requirement":
            req_id = request.POST.get("requirement_id")
            req = ServiceRequirement.objects.filter(id=req_id, service=service).first()
            if req:
                req.delete()
                log_audit_event(
                    action="service.requirement_deleted",
                    entity_type="ServiceRequirement",
                    entity_id=req_id,
                    actor=request.user,
                    request=request,
                    metadata={"service_slug": service.slug},
                )
                messages.success(request, "Requirement removed.")
            return redirect("manage:service_edit", slug=service.slug)

    eligibility_reqs = service.requirements.filter(
        requirement_type=ServiceRequirement.RequirementType.ELIGIBILITY
    )
    document_reqs = service.requirements.filter(
        requirement_type=ServiceRequirement.RequirementType.DOCUMENT
    )
    return render(
        request,
        "admin_dashboard/service_edit.html",
        {
            "service": service,
            "price_tag": _format_price_tag(service),
            "categories": ServiceCategory.objects.all(),
            "pricing_choices": Service.PricingModel.choices,
            "eligibility_reqs": eligibility_reqs,
            "document_reqs": document_reqs,
        },
    )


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
    status_filter = (request.GET.get("status") or "all").strip()
    valid_statuses = {val for val, _ in SupportTicket.Status.choices}

    qs = SupportTicket.objects.select_related(
        "client__user", "assigned_staff__user", "application"
    ).annotate(message_count=Count("messages"))

    if status_filter in valid_statuses:
        qs = qs.filter(status=status_filter)
    else:
        status_filter = "all"

    tickets = [
        {
            "ref": t.reference_number,
            "subject": t.subject,
            "client_name": t.client.user.full_name,
            "client_email": t.client.user.email,
            "priority": t.get_priority_display(),
            "priority_tone": "danger" if t.priority == "urgent" else ("warning" if t.priority == "high" else "neutral"),
            "status": t.get_status_display(),
            "tone": _tone(t.status),
            "assigned_staff": t.assigned_staff.user.full_name if t.assigned_staff else "Unassigned",
            "message_count": t.message_count,
            "updated": t.updated_at.strftime("%d %b %Y, %H:%M"),
        }
        for t in qs[:50]
    ]

    status_tabs = [("all", "All")] + list(SupportTicket.Status.choices)
    return render(
        request,
        "admin_dashboard/support.html",
        {
            "tickets": tickets,
            "status_filter": status_filter,
            "status_tabs": status_tabs,
        },
    )


@staff_required()
def support_detail_view(request, ref: str):
    ticket = get_object_or_404(
        SupportTicket.objects.select_related(
            "client__user", "application", "assigned_staff__user"
        ),
        reference_number=ref,
    )

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "update_ticket":
            new_status = (request.POST.get("status") or ticket.status).strip()
            new_priority = (request.POST.get("priority") or ticket.priority).strip()
            staff_id = request.POST.get("assigned_staff") or None

            valid_statuses = {val for val, _ in SupportTicket.Status.choices}
            valid_priorities = {val for val, _ in SupportTicket.Priority.choices}
            if new_status not in valid_statuses or new_priority not in valid_priorities:
                messages.error(request, "Invalid ticket status or priority selected.")
                return redirect("manage:support_detail", ref=ticket.reference_number)

            old_status = ticket.status
            ticket.status = new_status
            ticket.priority = new_priority
            ticket.assigned_staff = StaffProfile.objects.filter(id=staff_id).first() if staff_id else None

            if new_status in {SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED}:
                if not ticket.resolved_at:
                    ticket.resolved_at = timezone.now()
            else:
                ticket.resolved_at = None

            ticket.save()
            log_audit_event(
                action="support_ticket.updated",
                entity_type="SupportTicket",
                entity_id=ticket.id,
                actor=request.user,
                request=request,
                metadata={
                    "reference_number": ticket.reference_number,
                    "from_status": old_status,
                    "to_status": new_status,
                    "priority": new_priority,
                },
            )
            messages.success(request, f"Ticket {ticket.reference_number} updated.")
            return redirect("manage:support_detail", ref=ticket.reference_number)

        if action == "reply":
            body = (request.POST.get("body") or "").strip()
            visibility = (request.POST.get("visibility") or "client").strip()
            is_internal = visibility == "internal"
            mark_awaiting = request.POST.get("mark_awaiting") == "1"

            if not body:
                messages.error(request, "Please enter a message before posting.")
                return redirect("manage:support_detail", ref=ticket.reference_number)

            SupportMessage.objects.create(
                ticket=ticket,
                sender=request.user,
                body=body,
                is_internal=is_internal,
            )

            if not is_internal and mark_awaiting and ticket.status in {
                SupportTicket.Status.OPEN,
                SupportTicket.Status.IN_PROGRESS,
            }:
                ticket.status = SupportTicket.Status.AWAITING_CLIENT
            ticket.save(update_fields=["status", "updated_at"])

            if not is_internal:
                notify_user(
                    recipient=ticket.client.user,
                    title=f"Support Reply: {ticket.reference_number}",
                    message=(
                        f"Hello {ticket.client.user.full_name or 'Client'},\n\n"
                        f"Our team has replied to your support ticket '{ticket.subject}' ({ticket.reference_number}):\n\n"
                        f"{body[:600]}\n\n"
                        f"Log in to your Client Portal to view the full conversation."
                    ),
                    event_type="support_reply",
                    link_url=f"/portal/support/{ticket.reference_number}/",
                    send_email=True,
                )

            log_audit_event(
                action="support_ticket.internal_note" if is_internal else "support_ticket.replied",
                entity_type="SupportTicket",
                entity_id=ticket.id,
                actor=request.user,
                request=request,
                metadata={"reference_number": ticket.reference_number, "is_internal": is_internal},
            )
            messages.success(
                request,
                "Internal staff note saved." if is_internal else "Reply sent to the client.",
            )
            return redirect("manage:support_detail", ref=ticket.reference_number)

    thread = ticket.messages.select_related("sender")
    return render(
        request,
        "admin_dashboard/support_detail.html",
        {
            "ticket": ticket,
            "tone": _tone(ticket.status),
            "priority_tone": "danger" if ticket.priority == "urgent" else ("warning" if ticket.priority == "high" else "neutral"),
            "status_choices": SupportTicket.Status.choices,
            "priority_choices": SupportTicket.Priority.choices,
            "staff_list": StaffProfile.objects.select_related("user"),
            "thread": thread,
        },
    )


def _cms_status_tone(status: str) -> str:
    if status == PublishStatus.PUBLISHED:
        return "success"
    if status == PublishStatus.DRAFT:
        return "warning"
    return "neutral"


@staff_required()
def content_view(request):
    valid_tabs = {"faqs", "pages", "announcements", "testimonials", "blog"}
    tab = (request.GET.get("tab") or "faqs").strip()
    if tab not in valid_tabs:
        tab = "faqs"

    edit_id = (request.GET.get("edit") or "").strip() or None
    valid_statuses = {val for val, _ in PublishStatus.choices}

    if request.method == "POST":
        entity = (request.POST.get("entity") or tab).strip()
        action = (request.POST.get("action") or "save").strip()
        item_id = (request.POST.get("item_id") or "").strip() or None
        redirect_url = f"{reverse('manage:content')}?tab={entity}"

        if action == "delete" and item_id:
            model_map = {
                "faqs": FAQ,
                "pages": Page,
                "announcements": Announcement,
                "testimonials": Testimonial,
                "blog": BlogPost,
            }
            model_cls = model_map.get(entity)
            if model_cls:
                obj = get_object_or_404(model_cls, id=item_id)
                obj.delete()
                log_audit_event(
                    action=f"cms.{entity}.deleted",
                    entity_type=model_cls.__name__,
                    entity_id=item_id,
                    actor=request.user,
                    request=request,
                )
                messages.success(request, "Item deleted.")
            return redirect(redirect_url)

        status_val = (request.POST.get("status") or PublishStatus.DRAFT).strip()
        if status_val not in valid_statuses:
            status_val = PublishStatus.DRAFT

        if entity == "faqs":
            question = (request.POST.get("question") or "").strip()
            answer = (request.POST.get("answer") or "").strip()
            try:
                display_order = max(0, int(request.POST.get("display_order") or 0))
            except ValueError:
                display_order = 0
            if not question or not answer:
                messages.error(request, "Question and answer are required.")
                return redirect(redirect_url)
            if item_id:
                obj = get_object_or_404(FAQ, id=item_id)
                obj.question = question
                obj.answer = answer
                obj.display_order = display_order
                obj.status = status_val
                obj.save()
                messages.success(request, "FAQ updated.")
            else:
                obj = FAQ.objects.create(
                    question=question,
                    answer=answer,
                    display_order=display_order,
                    status=status_val,
                )
                messages.success(request, "FAQ created.")
            log_audit_event(
                action="cms.faqs.saved",
                entity_type="FAQ",
                entity_id=obj.id,
                actor=request.user,
                request=request,
                metadata={"status": obj.status},
            )
            return redirect(redirect_url)

        if entity == "pages":
            title = (request.POST.get("title") or "").strip()
            slug = slugify((request.POST.get("slug") or title).strip())
            body = (request.POST.get("body") or "").strip()
            seo_title = (request.POST.get("seo_title") or "").strip()
            seo_description = (request.POST.get("seo_description") or "").strip()
            if not title or not slug:
                messages.error(request, "Page title and slug are required.")
                return redirect(redirect_url)
            if Page.objects.filter(slug=slug).exclude(id=item_id).exists():
                messages.error(request, f"A page with slug '{slug}' already exists.")
                return redirect(redirect_url)
            if item_id:
                obj = get_object_or_404(Page, id=item_id)
                obj.title = title
                obj.slug = slug
                obj.body = body
                obj.seo_title = seo_title
                obj.seo_description = seo_description
                obj.status = status_val
                obj.updated_by = request.user
                if status_val == PublishStatus.PUBLISHED and not obj.published_at:
                    obj.published_at = timezone.now()
                obj.save()
                messages.success(request, f"Page '{obj.title}' updated.")
            else:
                obj = Page.objects.create(
                    title=title,
                    slug=slug,
                    body=body,
                    seo_title=seo_title,
                    seo_description=seo_description,
                    status=status_val,
                    updated_by=request.user,
                    published_at=timezone.now() if status_val == PublishStatus.PUBLISHED else None,
                )
                messages.success(request, f"Page '{obj.title}' created.")
            log_audit_event(
                action="cms.pages.saved",
                entity_type="Page",
                entity_id=obj.id,
                actor=request.user,
                request=request,
                metadata={"slug": obj.slug, "status": obj.status},
            )
            return redirect(redirect_url)

        if entity == "announcements":
            title = (request.POST.get("title") or "").strip()
            body = (request.POST.get("body") or "").strip()
            if not title or not body:
                messages.error(request, "Announcement title and body are required.")
                return redirect(redirect_url)
            if item_id:
                obj = get_object_or_404(Announcement, id=item_id)
                obj.title = title
                obj.body = body
                obj.status = status_val
                if status_val == PublishStatus.PUBLISHED and not obj.published_at:
                    obj.published_at = timezone.now()
                obj.save()
                messages.success(request, "Announcement updated.")
            else:
                obj = Announcement.objects.create(
                    title=title,
                    body=body,
                    status=status_val,
                    published_at=timezone.now() if status_val == PublishStatus.PUBLISHED else None,
                )
                messages.success(request, "Announcement created.")
            log_audit_event(
                action="cms.announcements.saved",
                entity_type="Announcement",
                entity_id=obj.id,
                actor=request.user,
                request=request,
                metadata={"status": obj.status},
            )
            return redirect(redirect_url)

        if entity == "testimonials":
            author_name = (request.POST.get("author_name") or "").strip()
            business_name = (request.POST.get("business_name") or "").strip()
            quote = (request.POST.get("quote") or "").strip()
            is_approved = request.POST.get("is_approved") == "1"
            if not author_name or not quote:
                messages.error(request, "Author name and quote are required.")
                return redirect(redirect_url)
            if status_val == PublishStatus.PUBLISHED and not is_approved:
                messages.error(request, "Testimonials must be marked as approved before publishing.")
                return redirect(redirect_url)
            if item_id:
                obj = get_object_or_404(Testimonial, id=item_id)
                obj.author_name = author_name
                obj.business_name = business_name
                obj.quote = quote
                obj.is_approved = is_approved
                obj.status = status_val
                obj.save()
                messages.success(request, "Testimonial updated.")
            else:
                obj = Testimonial.objects.create(
                    author_name=author_name,
                    business_name=business_name,
                    quote=quote,
                    is_approved=is_approved,
                    status=status_val,
                )
                messages.success(request, "Testimonial added.")
            log_audit_event(
                action="cms.testimonials.saved",
                entity_type="Testimonial",
                entity_id=obj.id,
                actor=request.user,
                request=request,
                metadata={"is_approved": obj.is_approved, "status": obj.status},
            )
            return redirect(redirect_url)

        if entity == "blog":
            title = (request.POST.get("title") or "").strip()
            slug = slugify((request.POST.get("slug") or title).strip())
            excerpt = (request.POST.get("excerpt") or "").strip()
            body = (request.POST.get("body") or "").strip()
            seo_title = (request.POST.get("seo_title") or "").strip()
            seo_description = (request.POST.get("seo_description") or "").strip()
            if not title or not slug or not body:
                messages.error(request, "Title, slug and body are required.")
                return redirect(redirect_url)
            if BlogPost.objects.filter(slug=slug).exclude(id=item_id).exists():
                messages.error(request, f"A blog post with slug '{slug}' already exists.")
                return redirect(redirect_url)
            if item_id:
                obj = get_object_or_404(BlogPost, id=item_id)
                obj.title = title
                obj.slug = slug
                obj.excerpt = excerpt
                obj.body = body
                obj.seo_title = seo_title
                obj.seo_description = seo_description
                obj.status = status_val
                if status_val == PublishStatus.PUBLISHED and not obj.published_at:
                    obj.published_at = timezone.now()
                obj.save()
                messages.success(request, f"Post '{obj.title}' updated.")
            else:
                obj = BlogPost.objects.create(
                    title=title,
                    slug=slug,
                    excerpt=excerpt,
                    body=body,
                    author=request.user,
                    seo_title=seo_title,
                    seo_description=seo_description,
                    status=status_val,
                    published_at=timezone.now() if status_val == PublishStatus.PUBLISHED else None,
                )
                messages.success(request, f"Post '{obj.title}' created.")
            log_audit_event(
                action="cms.blog.saved",
                entity_type="BlogPost",
                entity_id=obj.id,
                actor=request.user,
                request=request,
                metadata={"slug": obj.slug, "status": obj.status},
            )
            return redirect(redirect_url)

        return redirect("manage:content")

    model_map = {
        "faqs": FAQ,
        "pages": Page,
        "announcements": Announcement,
        "testimonials": Testimonial,
        "blog": BlogPost,
    }
    editing_item = None
    if edit_id:
        editing_item = model_map[tab].objects.filter(id=edit_id).first()

    items_qs = model_map[tab].objects.all()
    items = []
    for obj in items_qs:
        items.append({"obj": obj, "tone": _cms_status_tone(obj.status)})

    counts = {
        "faqs": FAQ.objects.count(),
        "pages": Page.objects.count(),
        "announcements": Announcement.objects.count(),
        "testimonials": Testimonial.objects.count(),
        "blog": BlogPost.objects.count(),
    }

    tabs = [
        {"key": "faqs", "label": "FAQs", "icon": "help-circle", "count": counts["faqs"]},
        {"key": "pages", "label": "Pages", "icon": "file-text", "count": counts["pages"]},
        {"key": "announcements", "label": "Announcements", "icon": "megaphone", "count": counts["announcements"]},
        {"key": "testimonials", "label": "Testimonials", "icon": "quote", "count": counts["testimonials"]},
        {"key": "blog", "label": "Blog Posts", "icon": "book-open", "count": counts["blog"]},
    ]

    return render(
        request,
        "admin_dashboard/content.html",
        {
            "tab": tab,
            "tabs": tabs,
            "items": items,
            "editing_item": editing_item,
            "status_choices": PublishStatus.choices,
        },
    )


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
    from apps.accounts.models import TOTPDevice

    totp_device = TOTPDevice.objects.filter(user=request.user, is_confirmed=True).first()
    return render(
        request,
        "admin_dashboard/settings.html",
        {"totp_enabled": bool(totp_device), "totp_device": totp_device},
    )


@staff_required()
def two_factor_setup_view(request):
    from apps.accounts.models import TOTPDevice
    from apps.accounts.totp import generate_totp_secret, get_totp_uri, verify_totp_code

    device = TOTPDevice.objects.filter(user=request.user).first()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "enable":
            if not device or device.is_confirmed:
                messages.error(request, "Start setup first to generate a secret key.")
                return redirect("manage:two_factor_setup")
            code = (request.POST.get("code") or "").strip()
            is_valid, matched_step = verify_totp_code(device.secret, code)
            if is_valid:
                device.is_confirmed = True
                device.confirmed_at = timezone.now()
                device.last_used_timestep = matched_step
                device.save(update_fields=["is_confirmed", "confirmed_at", "last_used_timestep"])
                log_audit_event(
                    action="account.2fa_enabled",
                    entity_type="User",
                    entity_id=str(request.user.id),
                    actor=request.user,
                    request=request,
                )
                messages.success(request, "Two-factor authentication is now enabled for your account.")
            else:
                messages.error(request, "Invalid 6-digit code. Check your authenticator app clock and try again.")
            return redirect("manage:two_factor_setup")

        if action == "disable":
            password = request.POST.get("password") or ""
            if not request.user.check_password(password):
                messages.error(request, "Incorrect password. Two-factor authentication was not disabled.")
                return redirect("manage:two_factor_setup")
            if device:
                device.delete()
            log_audit_event(
                action="account.2fa_disabled",
                entity_type="User",
                entity_id=str(request.user.id),
                actor=request.user,
                request=request,
            )
            messages.success(request, "Two-factor authentication has been disabled.")
            return redirect("manage:two_factor_setup")

        if action == "regenerate":
            secret = generate_totp_secret()
            if device:
                device.secret = secret
                device.is_confirmed = False
                device.confirmed_at = None
                device.last_used_timestep = None
                device.save()
            else:
                device = TOTPDevice.objects.create(user=request.user, secret=secret, is_confirmed=False)
            messages.info(request, "A new setup key has been generated. Enter a code to activate it.")
            return redirect("manage:two_factor_setup")

    if not device:
        device = TOTPDevice.objects.create(
            user=request.user,
            secret=generate_totp_secret(),
            is_confirmed=False,
        )

    totp_uri = get_totp_uri(device.secret, request.user.email) if not device.is_confirmed else ""
    return render(
        request,
        "admin_dashboard/two_factor_setup.html",
        {"device": device, "totp_uri": totp_uri},
    )
