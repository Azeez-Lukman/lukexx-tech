"""Live database-backed Client Portal views (strictly protected by @client_required)."""
import uuid
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.permissions import client_required
from apps.applications.models import ApplicationComment, ServiceApplication
from apps.applications.services import submit_application
from apps.appointments.models import Appointment, AppointmentType
from apps.audit.services import log_audit_event
from apps.businesses.models import BusinessProfile
from apps.documents.models import Document
from apps.documents.services import validate_uploaded_file
from apps.notifications.models import Notification
from apps.notifications.services import notify_user
from apps.payments.models import Invoice, Payment
from apps.services.models import Service, ServiceCategory
from apps.support.models import SupportMessage, SupportTicket

from .models import ClientProfile


def _get_client_profile(user) -> ClientProfile:
    profile, _ = ClientProfile.objects.get_or_create(user=user)
    return profile


def _status_tone(status: str) -> str:
    if status in {"completed", "paid", "confirmed", "approved", "registered", "resolved", "closed"}:
        return "success"
    if status in {"awaiting_client_info", "payment_pending", "pending_verification", "partially_paid", "proposed", "requested", "on_hold"}:
        return "warning"
    if status in {"rejected", "failed", "cancelled", "overdue"}:
        return "danger"
    if status in {"in_progress", "under_review", "open", "issued"}:
        return "info"
    return "neutral"


@client_required
def overview_view(request):
    client = _get_client_profile(request.user)
    apps_qs = ServiceApplication.objects.filter(client=client).select_related("service", "business")
    businesses = BusinessProfile.objects.filter(client=client)[:4]
    notifications = Notification.objects.filter(recipient=request.user)[:5]
    rejected_docs = Document.objects.filter(client=client, review_status=Document.ReviewStatus.REJECTED)

    active_count = apps_qs.exclude(
        status__in=[
            ServiceApplication.Status.COMPLETED,
            ServiceApplication.Status.CANCELLED,
            ServiceApplication.Status.REJECTED,
            ServiceApplication.Status.CLOSED,
        ]
    ).count()
    pending_actions_count = apps_qs.filter(
        status__in=[ServiceApplication.Status.AWAITING_CLIENT_INFO, ServiceApplication.Status.PAYMENT_PENDING]
    ).count() + rejected_docs.count()
    outstanding_invoices = Invoice.objects.filter(
        client=client, status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIALLY_PAID]
    ).count()
    completed_count = apps_qs.filter(status=ServiceApplication.Status.COMPLETED).count()

    recent_apps = [
        {
            "ref": a.reference_number,
            "service": a.service.name,
            "business": a.business.business_name if a.business else "Personal",
            "status": a.get_status_display(),
            "tone": _status_tone(a.status),
            "updated": a.updated_at.strftime("%d %b %Y"),
        }
        for a in apps_qs[:5]
    ]
    biz_cards = [
        {
            "id": str(b.id),
            "name": b.business_name,
            "status": b.get_registration_status_display(),
            "status_tone": _status_tone(b.registration_status),
            "stage": b.get_journey_stage_display(),
            "compliance_due": b.compliance_records.order_by("due_date").first(),
        }
        for b in businesses
    ]
    notif_items = [
        {
            "title": n.title,
            "detail": n.message,
            "time": n.created_at.strftime("%d %b %Y"),
            "unread": not n.is_read,
        }
        for n in notifications
    ]

    return render(
        request,
        "client/overview.html",
        {
            "client": request.user,
            "first_name": (request.user.full_name or request.user.email).split()[0],
            "active_count": active_count,
            "pending_actions_count": pending_actions_count,
            "outstanding_invoices": outstanding_invoices,
            "completed_count": completed_count,
            "action_doc": rejected_docs.first(),
            "applications": recent_apps,
            "businesses": biz_cards,
            "notifications": notif_items,
        },
    )


@client_required
def applications_view(request):
    client = _get_client_profile(request.user)
    apps = [
        {
            "ref": a.reference_number,
            "service": a.service.name,
            "business": a.business.business_name if a.business else "Personal",
            "status": a.get_status_display(),
            "tone": _status_tone(a.status),
            "updated": a.updated_at.strftime("%d %b %Y"),
        }
        for a in ServiceApplication.objects.filter(client=client).select_related("service", "business")
    ]
    return render(request, "client/applications.html", {"applications": apps})


@client_required
def application_detail_view(request, ref: str):
    client = _get_client_profile(request.user)
    app_obj = get_object_or_404(
        ServiceApplication.objects.select_related("service", "business", "assigned_staff__user"),
        client=client,
        reference_number=ref,
    )

    if request.method == "POST":
        body = (request.POST.get("body") or "").strip()
        if not body:
            messages.error(request, "Please enter a message before posting.")
            return redirect("portal:application_detail", ref=app_obj.reference_number)

        ApplicationComment.objects.create(
            application=app_obj,
            author=request.user,
            body=body,
            is_internal=False,
        )
        app_obj.save(update_fields=["updated_at"])

        if app_obj.assigned_staff and app_obj.assigned_staff.user_id:
            notify_user(
                recipient=app_obj.assigned_staff.user,
                title=f"Client Update: {app_obj.reference_number}",
                message=(
                    f"{request.user.full_name or request.user.email} posted a message on "
                    f"application {app_obj.reference_number} ({app_obj.service.name}):\n\n{body[:600]}"
                ),
                event_type="application_client_comment",
                link_url=f"/manage/applications/{app_obj.reference_number}/",
                send_email=True,
            )

        log_audit_event(
            action="application.client_commented",
            entity_type="ServiceApplication",
            entity_id=app_obj.id,
            actor=request.user,
            request=request,
            metadata={"reference_number": app_obj.reference_number},
        )
        messages.success(request, "Your message has been posted to this application.")
        return redirect("portal:application_detail", ref=app_obj.reference_number)

    history = app_obj.status_history.filter(client_visible=True)
    # CRITICAL: Never expose internal staff comments to clients
    client_comments = app_obj.comments.filter(is_internal=False).select_related("author")
    return render(
        request,
        "client/application_detail.html",
        {
            "app": {
                "ref": app_obj.reference_number,
                "service": app_obj.service.name,
                "business": app_obj.business.business_name if app_obj.business else "Personal",
                "status": app_obj.get_status_display(),
                "tone": _status_tone(app_obj.status),
                "updated": app_obj.updated_at.strftime("%d %b %Y"),
                "assigned_staff": app_obj.assigned_staff.user.full_name if app_obj.assigned_staff else "Unassigned",
                "summary": app_obj.request_summary,
            },
            "history": history,
            "client_comments": client_comments,
        },
    )


@client_required
def new_application_view(request):
    import json
    from apps.services.models import ServiceRequirement
    from apps.services.utils import build_requirements_template

    client = _get_client_profile(request.user)
    categories = ServiceCategory.objects.filter(is_active=True).prefetch_related("services__requirements")
    businesses = BusinessProfile.objects.filter(client=client)

    templates_by_slug: dict[str, str] = {}
    for cat in categories:
        for svc in cat.services.all():
            if not svc.is_active:
                continue
            reqs = list(svc.requirements.all())
            elig = [r.label for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.ELIGIBILITY]
            docs = [r.label for r in reqs if r.requirement_type == ServiceRequirement.RequirementType.DOCUMENT]
            templates_by_slug[svc.slug] = build_requirements_template(
                title=svc.name,
                requirements=elig,
                documents=docs,
            )

    selected_slug = (request.GET.get("service") or request.POST.get("service") or "").strip()
    initial_details = templates_by_slug.get(selected_slug, "")

    if request.method == "POST":
        service_slug = request.POST.get("service", "")
        business_id = request.POST.get("business") or None
        details = (request.POST.get("details") or "").strip()
        service = Service.objects.filter(slug=service_slug, is_active=True).first()
        business = BusinessProfile.objects.filter(id=business_id, client=client).first() if business_id else None

        if not service:
            messages.error(request, "Please select a valid service.")
        else:
            from apps.services.utils import is_unfilled_template

            blank_tpl = templates_by_slug.get(service.slug, "")
            if is_unfilled_template(details, blank_tpl):
                messages.error(request, "Please fill in the required details before submitting your application.")
                initial_details = details or blank_tpl
                return render(
                    request,
                    "client/new_application.html",
                    {
                        "categories": [
                            {"title": c.name, "services": [{"slug": s.slug, "title": s.name} for s in c.services.filter(is_active=True)]}
                            for c in categories
                        ],
                        "businesses": [{"id": str(b.id), "name": b.business_name, "status": b.get_registration_status_display()} for b in businesses],
                        "selected_slug": service.slug,
                        "initial_details": initial_details,
                        "templates_json": json.dumps(templates_by_slug),
                    },
                )
            try:
                app_obj = submit_application(
                    client=client,
                    service=service,
                    business=business,
                    request_summary=details,
                    actor=request.user,
                    request=request,
                )
                # Attach uploaded supporting documents (supports labeled per-slot uploads + multi-file fallback)
                uploaded_count = 0
                for field_name, uploaded in request.FILES.items():
                    if field_name.startswith("doc_slot_"):
                        slot_idx = field_name.replace("doc_slot_", "")
                        label = (request.POST.get(f"doc_label_{slot_idx}") or uploaded.name).strip()
                        try:
                            validate_uploaded_file(uploaded)
                            Document.objects.create(
                                client=client,
                                application=app_obj,
                                title=label[:255],
                                file=uploaded,
                                original_filename=uploaded.name,
                                file_size=uploaded.size,
                                content_type=getattr(uploaded, "content_type", ""),
                                uploaded_by=request.user,
                            )
                            uploaded_count += 1
                        except ValidationError as file_exc:
                            messages.warning(request, f"Skipped '{uploaded.name}': {' '.join(file_exc.messages)}")

                for uploaded in request.FILES.getlist("documents"):
                    try:
                        validate_uploaded_file(uploaded)
                        Document.objects.create(
                            client=client,
                            application=app_obj,
                            title=uploaded.name,
                            file=uploaded,
                            original_filename=uploaded.name,
                            file_size=uploaded.size,
                            content_type=getattr(uploaded, "content_type", ""),
                            uploaded_by=request.user,
                        )
                        uploaded_count += 1
                    except ValidationError as file_exc:
                        messages.warning(request, f"Skipped '{uploaded.name}': {' '.join(file_exc.messages)}")

                return_to_service = request.POST.get("return_to") == "service"

                # Fixed-price service -> auto-generate invoice & go straight to Payment Page
                from decimal import Decimal
                if (
                    service.pricing_model == Service.PricingModel.FIXED
                    and service.base_price is not None
                    and service.base_price > Decimal("0.00")
                ):
                    from apps.payments.services import create_invoice_for_application

                    invoice = create_invoice_for_application(
                        application=app_obj,
                        actor=request.user,
                        request=request,
                    )
                    app_obj.status = ServiceApplication.Status.PAYMENT_PENDING
                    app_obj.save(update_fields=["status", "updated_at"])
                    msg = f"Application saved ({app_obj.reference_number})."
                    if uploaded_count:
                        msg += f" {uploaded_count} document(s) attached."
                    msg += " Complete payment below to begin processing."
                    messages.success(request, msg)
                    if return_to_service:
                        return redirect("public:service_detail", slug=service.slug)
                    return redirect("portal:pay_invoice", invoice_number=invoice.invoice_number)

                msg = f"Application submitted ({app_obj.reference_number})."
                if uploaded_count:
                    msg += f" {uploaded_count} document(s) attached."
                messages.success(request, msg)
                if return_to_service:
                    return redirect("public:service_detail", slug=service.slug)
                return redirect("portal:application_detail", ref=app_obj.reference_number)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
        initial_details = details

    return render(
        request,
        "client/new_application.html",
        {
            "categories": [
                {"title": c.name, "services": [{"slug": s.slug, "title": s.name} for s in c.services.filter(is_active=True)]}
                for c in categories
            ],
            "businesses": [{"id": str(b.id), "name": b.business_name, "status": b.get_registration_status_display()} for b in businesses],
            "selected_slug": selected_slug,
            "initial_details": initial_details,
            "templates_json": json.dumps(templates_by_slug),
        },
    )


@client_required
def businesses_view(request):
    client = _get_client_profile(request.user)
    if request.method == "POST":
        name = (request.POST.get("business_name") or "").strip()
        reg_status = request.POST.get("registration_status") or BusinessProfile.RegistrationStatus.PROPOSED
        cac_number = (request.POST.get("cac_number") or "").strip() or None
        category = (request.POST.get("category") or "").strip()
        stage = request.POST.get("journey_stage") or BusinessProfile.JourneyStage.IDEA

        if not name:
            messages.error(request, "Business name is required.")
        else:
            BusinessProfile.objects.create(
                client=client,
                business_name=name,
                registration_status=reg_status,
                cac_number=cac_number,
                category=category,
                journey_stage=stage,
            )
            messages.success(request, f"Business profile '{name}' added.")
            return redirect("portal:businesses")

    businesses = [
        {
            "id": str(b.id),
            "name": b.business_name,
            "status": b.get_registration_status_display(),
            "status_tone": _status_tone(b.registration_status),
            "cac_number": b.cac_number or "Not yet registered",
            "category": b.category or "General",
            "stage": b.get_journey_stage_display(),
            "compliance_due": b.compliance_records.order_by("due_date").first(),
        }
        for b in BusinessProfile.objects.filter(client=client)
    ]
    return render(request, "client/businesses.html", {"businesses": businesses})


@client_required
def business_detail_view(request, biz_id: str):
    client = _get_client_profile(request.user)
    try:
        parsed_id = uuid.UUID(biz_id)
    except ValueError:
        raise Http404("Business not found.")
    biz = get_object_or_404(BusinessProfile, client=client, id=parsed_id)
    compliance_records = biz.compliance_records.order_by("due_date")
    goals = biz.goals.all()
    return render(
        request,
        "client/business_detail.html",
        {
            "business": {
                "id": str(biz.id),
                "name": biz.business_name,
                "status": biz.get_registration_status_display(),
                "status_tone": _status_tone(biz.registration_status),
                "cac_number": biz.cac_number or "Not yet registered",
                "category": biz.category or "General",
                "stage": biz.get_journey_stage_display(),
            },
            "compliance_records": compliance_records,
            "goals": goals,
        },
    )


@client_required
def payments_view(request):
    client = _get_client_profile(request.user)
    invoices_qs = Invoice.objects.filter(client=client).select_related("application__service")
    payments_qs = Payment.objects.filter(client=client)
    invoices = [
        {
            "number": inv.invoice_number,
            "service": inv.application.service.name if inv.application else "General Invoice",
            "total": f"{inv.currency} {inv.total_amount:,.2f}",
            "balance": f"{inv.currency} {inv.balance_due:,.2f}",
            "raw_status": inv.status,
            "status": inv.get_status_display(),
            "tone": _status_tone(inv.status),
        }
        for inv in invoices_qs
    ]
    return render(
        request,
        "client/payments.html",
        {
            "invoices": invoices,
            "outstanding_count": invoices_qs.filter(status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIALLY_PAID]).count(),
            "pending_verify_count": payments_qs.filter(status=Payment.Status.PENDING_VERIFICATION).count(),
            "confirmed_count": payments_qs.filter(status=Payment.Status.CONFIRMED).count(),
        },
    )


@client_required
def pay_invoice_view(request, invoice_number: str):
    from django.conf import settings
    from apps.payments.services import submit_manual_payment_evidence

    client = _get_client_profile(request.user)
    invoice = get_object_or_404(
        Invoice.objects.select_related("application__service"),
        client=client,
        invoice_number=invoice_number,
    )

    if request.method == "POST":
        return_to_service = request.POST.get("return_to") == "service" and invoice.application_id
        evidence = request.FILES.get("evidence_file")
        if not evidence:
            messages.error(request, "Please upload your payment receipt or transfer screenshot.")
            if return_to_service:
                return redirect("public:service_detail", slug=invoice.application.service.slug)
            return redirect("portal:pay_invoice", invoice_number=invoice.invoice_number)
        try:
            validate_uploaded_file(evidence)
            payment = submit_manual_payment_evidence(
                client=client,
                amount=invoice.balance_due if invoice.balance_due > 0 else invoice.total_amount,
                evidence_file=evidence,
                actor=request.user,
                request=request,
            )
            messages.success(
                request,
                f"Payment proof received ({payment.transaction_reference}). "
                "Status is Pending Verification until confirmed by our finance team.",
            )
            if return_to_service:
                return redirect("public:service_detail", slug=invoice.application.service.slug)
            return redirect("portal:payments")
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            if return_to_service:
                return redirect("public:service_detail", slug=invoice.application.service.slug)
            return redirect("portal:pay_invoice", invoice_number=invoice.invoice_number)

    symbol = "₦" if invoice.currency == "NGN" else f"{invoice.currency} "
    amount_display = f"{symbol}{invoice.balance_due:,.2f}"
    bank_configured = bool(
        getattr(settings, "BANK_NAME", "")
        and getattr(settings, "BANK_ACCOUNT_NAME", "")
        and getattr(settings, "BANK_ACCOUNT_NUMBER", "")
    )
    return render(
        request,
        "client/pay_invoice.html",
        {
            "invoice": invoice,
            "tone": _status_tone(invoice.status),
            "amount_display": amount_display,
            "bank_configured": bank_configured,
            "bank_name": getattr(settings, "BANK_NAME", ""),
            "bank_account_name": getattr(settings, "BANK_ACCOUNT_NAME", ""),
            "bank_account_number": getattr(settings, "BANK_ACCOUNT_NUMBER", ""),
        },
    )


@client_required
def documents_view(request):
    client = _get_client_profile(request.user)
    if request.method == "POST" and request.FILES.get("file"):
        uploaded = request.FILES["file"]
        title = (request.POST.get("title") or uploaded.name).strip()
        try:
            validate_uploaded_file(uploaded)
            Document.objects.create(
                client=client,
                title=title,
                file=uploaded,
                original_filename=uploaded.name,
                file_size=uploaded.size,
                content_type=getattr(uploaded, "content_type", ""),
                uploaded_by=request.user,
            )
            messages.success(request, "Document uploaded securely.")
            return redirect("portal:documents")
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))

    docs = [
        {
            "id": str(d.id),
            "name": d.title,
            "app_ref": d.application.reference_number if d.application else "General",
            "uploaded": d.created_at.strftime("%d %b %Y"),
            "status": d.get_review_status_display(),
            "tone": _status_tone(d.review_status),
            "reason": d.rejection_reason,
        }
        for d in Document.objects.filter(client=client).select_related("application")
    ]
    return render(request, "client/documents.html", {"documents": docs})


@client_required
def appointments_view(request):
    from datetime import datetime
    from apps.appointments.services import book_appointment

    client = _get_client_profile(request.user)
    if request.method == "POST":
        type_id = request.POST.get("appointment_type")
        date_str = request.POST.get("date", "")
        time_str = request.POST.get("time", "")
        notes = (request.POST.get("notes") or "").strip()
        appt_type = AppointmentType.objects.filter(id=type_id, is_active=True).first()
        if not appt_type or not date_str or not time_str:
            messages.error(request, "Please choose an appointment type, date and time.")
        else:
            try:
                naive_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
                aware_dt = timezone.make_aware(naive_dt, timezone.get_current_timezone())
                book_appointment(client=client, appointment_type=appt_type, start_datetime=aware_dt, notes=notes)
                messages.success(request, f"Appointment requested for {aware_dt:%d %b %Y at %H:%M}.")
                return redirect("portal:appointments")
            except (ValueError, ValidationError) as exc:
                messages.error(request, str(exc))

    appts = [
        {
            "type": a.appointment_type.name,
            "date": a.start_datetime.strftime("%d %b %Y"),
            "time": a.start_datetime.strftime("%H:%M"),
            "staff": a.staff.user.full_name if a.staff else "To be assigned",
            "status": a.get_status_display(),
            "tone": _status_tone(a.status),
        }
        for a in Appointment.objects.filter(client=client).select_related("appointment_type", "staff__user")
    ]
    return render(
        request,
        "client/appointments.html",
        {"appointments": appts, "appointment_types": AppointmentType.objects.filter(is_active=True)},
    )


@client_required
def support_view(request):
    from django.db.models import Count, Q

    client = _get_client_profile(request.user)
    if request.method == "POST":
        subject = (request.POST.get("subject") or "").strip()
        message_body = (request.POST.get("message") or "").strip()
        priority = request.POST.get("priority") or SupportTicket.Priority.NORMAL
        if not subject:
            messages.error(request, "Please enter a subject for your request.")
        else:
            ref = f"TKT-{timezone.now().year}-{uuid.uuid4().hex[:6].upper()}"
            ticket = SupportTicket.objects.create(
                reference_number=ref,
                client=client,
                subject=subject,
                priority=priority,
            )
            if message_body:
                SupportMessage.objects.create(ticket=ticket, sender=request.user, body=message_body, is_internal=False)
            messages.success(request, f"Support request created ({ref}).")
            return redirect("portal:support_detail", ref=ref)

    tickets = [
        {
            "ref": t.reference_number,
            "subject": t.subject,
            "status": t.get_status_display(),
            "tone": _status_tone(t.status),
            "message_count": t.public_message_count,
            "updated": t.updated_at.strftime("%d %b %Y"),
        }
        for t in SupportTicket.objects.filter(client=client).annotate(
            public_message_count=Count("messages", filter=Q(messages__is_internal=False))
        )
    ]
    return render(request, "client/support.html", {"tickets": tickets})


@client_required
def support_detail_view(request, ref: str):
    client = _get_client_profile(request.user)
    ticket = get_object_or_404(
        SupportTicket.objects.select_related("application", "assigned_staff__user"),
        client=client,
        reference_number=ref,
    )

    if request.method == "POST":
        body = (request.POST.get("body") or "").strip()
        if not body:
            messages.error(request, "Please enter a message before sending.")
            return redirect("portal:support_detail", ref=ticket.reference_number)

        SupportMessage.objects.create(
            ticket=ticket,
            sender=request.user,
            body=body,
            is_internal=False,
        )
        # Re-open ticket if we were waiting on the client
        if ticket.status == SupportTicket.Status.AWAITING_CLIENT:
            ticket.status = SupportTicket.Status.OPEN
        ticket.save(update_fields=["status", "updated_at"])

        if ticket.assigned_staff and ticket.assigned_staff.user_id:
            notify_user(
                recipient=ticket.assigned_staff.user,
                title=f"Client Reply: {ticket.reference_number}",
                message=(
                    f"{request.user.full_name or request.user.email} replied to support ticket "
                    f"'{ticket.subject}' ({ticket.reference_number}):\n\n{body[:600]}"
                ),
                event_type="support_client_reply",
                link_url=f"/manage/support/{ticket.reference_number}/",
                send_email=True,
            )

        log_audit_event(
            action="support_ticket.client_replied",
            entity_type="SupportTicket",
            entity_id=ticket.id,
            actor=request.user,
            request=request,
            metadata={"reference_number": ticket.reference_number},
        )
        messages.success(request, "Your reply has been sent.")
        return redirect("portal:support_detail", ref=ticket.reference_number)

    # CRITICAL: Never expose internal staff notes to clients
    thread = ticket.messages.filter(is_internal=False).select_related("sender")
    return render(
        request,
        "client/support_detail.html",
        {
            "ticket": ticket,
            "tone": _status_tone(ticket.status),
            "priority_tone": "danger" if ticket.priority == "urgent" else ("warning" if ticket.priority == "high" else "neutral"),
            "thread": thread,
        },
    )


@client_required
def notifications_view(request):
    if request.method == "POST":
        Notification.objects.filter(recipient=request.user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
        messages.success(request, "All notifications marked as read.")
        return redirect("portal:notifications")

    notifs = [
        {
            "title": n.title,
            "detail": n.message,
            "time": n.created_at.strftime("%d %b %Y, %H:%M"),
            "unread": not n.is_read,
        }
        for n in Notification.objects.filter(recipient=request.user)
    ]
    return render(request, "client/notifications.html", {"notifications": notifs})


@client_required
def profile_view(request):
    client = _get_client_profile(request.user)
    if request.method == "POST":
        full_name = (request.POST.get("full_name") or "").strip()
        phone = (request.POST.get("phone_number") or "").strip()
        address = (request.POST.get("address") or "").strip()
        state = (request.POST.get("state") or "").strip()
        if full_name:
            request.user.full_name = full_name
            request.user.phone_number = phone
            request.user.save(update_fields=["full_name", "phone_number", "updated_at"])
            client.address = address
            client.state = state
            client.save(update_fields=["address", "state", "updated_at"])
            messages.success(request, "Your profile has been updated.")
            return redirect("portal:profile")
    return render(request, "client/profile.html", {"client": request.user, "profile": client})
