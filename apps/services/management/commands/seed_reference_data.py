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

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Role groups
        for name in DEFAULT_ROLE_GROUPS:
            Group.objects.get_or_create(name=name)

        # 2. Appointment types
        for name, slug, duration in DEFAULT_APPOINTMENT_TYPES:
            AppointmentType.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "duration_minutes": duration},
            )

        # 3. Service categories, services & requirements (unpriced until approved pricing is set)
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
                service, s_created = Service.objects.update_or_create(
                    slug=svc_data["slug"],
                    defaults={
                        "category": category,
                        "name": svc_data["title"],
                        "summary": svc_data["summary"],
                        "description": svc_data["description"],
                        "display_order": svc_order,
                        "is_active": True,
                    },
                )
                if s_created:
                    svc_count += 1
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
