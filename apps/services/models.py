"""Configurable service catalogue models (no code changes required to manage services)."""
import uuid
from django.db import models


class ServiceCategory(models.Model):
    """Top-level service category (5 launch categories)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160, unique=True)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    clarification_notice = models.TextField(blank=True)
    icon_name = models.CharField(max_length=40, blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "services_category"
        ordering = ["display_order", "name"]

    def __str__(self) -> str:
        return self.name


class Service(models.Model):
    """Individual configurable service offered by Lukexx Technology."""

    class PricingModel(models.TextChoices):
        FIXED = "fixed", "Fixed Pricing"
        CUSTOM_QUOTE = "custom_quote", "Custom Quotation"
        CONSULTATION_FIRST = "consultation_first", "Consultation First"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.PROTECT,
        related_name="services",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    summary = models.CharField(max_length=300, blank=True)
    description = models.TextField()
    pricing_model = models.CharField(
        max_length=30,
        choices=PricingModel.choices,
        default=PricingModel.CONSULTATION_FIRST,
    )
    base_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="NGN")
    expected_delivery_note = models.CharField(max_length=200, blank=True)
    form_schema = models.JSONField(default=dict, blank=True)
    workflow_config = models.JSONField(default=dict, blank=True)
    requires_business_profile = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "services_service"
        ordering = ["category__display_order", "display_order", "name"]
        indexes = [
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self) -> str:
        return self.name


class ServiceRequirement(models.Model):
    """Checklist requirements or required documents per service."""

    class RequirementType(models.TextChoices):
        ELIGIBILITY = "eligibility", "Eligibility / Information"
        DOCUMENT = "document", "Required Document"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        related_name="requirements",
    )
    requirement_type = models.CharField(max_length=20, choices=RequirementType.choices)
    label = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_mandatory = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "services_requirement"
        ordering = ["display_order", "label"]

    def __str__(self) -> str:
        return f"{self.service.name}: {self.label}"
