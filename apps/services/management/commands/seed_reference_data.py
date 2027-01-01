"""Seed structural reference data only (NO fake client, business, or payment records)."""
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.appointments.models import AppointmentType
from apps.content.catalog_data import SERVICE_CATEGORIES
from apps.services.models import Service, ServiceCategory, ServiceRequirement

DEFAULT_ROLE_GROUPS = [
    "Super Administrator",
    "Administrator",
    "Operations Officer",
    "Identity & Compliance Specialist",
    "Finance Officer",
    "Customer Support Officer",
    "Content Manager",
    "Staff",
    "Client",
]

DEFAULT_APPOINTMENT_TYPES = [
    ("General Business Consultation", "general-consultation", 30),
    ("CAC Registration Advisory", "cac-advisory", 30),
    ("Website & Digital Discovery", "website-discovery", 45),
    ("Trademark & IP Guidance", "trademark-guidance", 30),
]


class Command(BaseCommand):
    help = "Idempotently seed structural reference data (categories, services, role groups, appointment types)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sync-catalog",
            action="store_true",
            help="Refresh approved pricing, delivery notes and requirements from catalog_data.py.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        from decimal import Decimal

        sync_catalog = bool(options.get("sync_catalog"))

        # 1. Role groups
        for name in DEFAULT_ROLE_GROUPS:
            Group.objects.get_or_create(name=name)

        # 2. Appointment types
        for name, slug, duration in DEFAULT_APPOINTMENT_TYPES:
            AppointmentType.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "duration_minutes": duration},
            )

        # 3. Service categories, services & requirements
        cat_count = 0
        svc_count = 0
        for order, cat_data in enumerate(SERVICE_CATEGORIES, start=1):
            category, created = ServiceCategory.objects.update_or_create(
                slug=cat_data["slug"],
                defaults={
                    "name": cat_data["title"],
                    "description": cat_data["description"],
                    "clarification_notice": cat_data.get("notice") or "",
                    "icon_name": cat_data.get("icon") or "",
                    "display_order": order,
                    "is_active": True,
                },
            )
            if created:
                cat_count += 1

            for svc_order, svc_data in enumerate(cat_data["services"], start=1):
                defaults = {
                    "category": category,
                    "name": svc_data["title"],
                    "summary": svc_data["summary"],
                    "description": svc_data["description"],
                    "display_order": svc_order,
                    "is_active": True,
                }
                if svc_data.get("pricing_model"):
                    defaults["pricing_model"] = svc_data["pricing_model"]
                if svc_data.get("base_price") is not None:
                    defaults["base_price"] = Decimal(str(svc_data["base_price"]))
                if svc_data.get("currency"):
                    defaults["currency"] = svc_data["currency"]
                if svc_data.get("delivery_note"):
                    defaults["expected_delivery_note"] = svc_data["delivery_note"]

                existing = Service.objects.filter(slug=svc_data["slug"]).first()
                if existing is None:
                    service = Service.objects.create(slug=svc_data["slug"], **defaults)
                    svc_count += 1
                    should_sync_reqs = True
                else:
                    service = existing
                    # Preserve custom admin edits unless --sync-catalog is passed; always fill approved defaults if unpriced
                    service.category = category
                    service.name = svc_data["title"]
                    service.summary = svc_data["summary"]
                    service.description = svc_data["description"]
                    service.display_order = svc_order
                    if sync_catalog or (service.base_price is None and svc_data.get("base_price") is not None):
                        if svc_data.get("pricing_model"):
                            service.pricing_model = svc_data["pricing_model"]
                        if "base_price" in svc_data:
                            service.base_price = (
                                Decimal(str(svc_data["base_price"]))
                                if svc_data["base_price"] is not None
                                else None
                            )
                        if svc_data.get("currency"):
                            service.currency = svc_data["currency"]
                    if sync_catalog or (not service.expected_delivery_note and svc_data.get("delivery_note")):
                        service.expected_delivery_note = svc_data.get("delivery_note", "")
                    service.save()
                    should_sync_reqs = sync_catalog

                if should_sync_reqs:
                    service.requirements.all().delete()
                    for r_order, req in enumerate(svc_data.get("requirements", []), start=1):
                        ServiceRequirement.objects.create(
                            service=service,
                            requirement_type=ServiceRequirement.RequirementType.ELIGIBILITY,
                            label=req,
                            display_order=r_order,
                        )
                    for d_order, doc in enumerate(svc_data.get("documents", []), start=1):
                        ServiceRequirement.objects.create(
                            service=service,
                            requirement_type=ServiceRequirement.RequirementType.DOCUMENT,
                            label=doc,
                            display_order=d_order,
                        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded structural reference data cleanly "
                f"(new categories: {cat_count}, new services: {svc_count})."
            )
        )
