"""Business profile models supporting proposed and registered businesses."""
import uuid
from django.db import models
from django.db.models import Q


class BusinessProfile(models.Model):
    """A client may own multiple proposed or officially registered businesses."""

    class RegistrationStatus(models.TextChoices):
        PROPOSED = "proposed", "Proposed / Unregistered"
        PENDING_REGISTRATION = "pending_registration", "Registration in Progress"
        REGISTERED = "registered", "Officially Registered"

    class JourneyStage(models.TextChoices):
        IDEA = "idea", "Idea Stage"
        STARTUP = "startup", "Startup Stage"
        ESTABLISHMENT = "establishment", "Establishment Stage"
        GROWTH = "growth", "Growth Stage"
        SUSTAINABILITY = "sustainability", "Sustainability Stage"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="businesses",
    )
    business_name = models.CharField(max_length=200)
    proposed_name = models.CharField(max_length=200, blank=True)
    registration_status = models.CharField(
        max_length=30,
        choices=RegistrationStatus.choices,
        default=RegistrationStatus.PROPOSED,
    )
    cac_number = models.CharField(max_length=60, null=True, blank=True)
    category = models.CharField(max_length=120, blank=True)
    industry = models.CharField(max_length=120, blank=True)
    business_address = models.TextField(blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=32, blank=True)
    establishment_date = models.DateField(null=True, blank=True)
    journey_stage = models.CharField(
        max_length=20,
        choices=JourneyStage.choices,
        default=JourneyStage.IDEA,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "businesses_profile"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cac_number"],
                condition=Q(cac_number__isnull=False) & ~Q(cac_number=""),
                name="uq_business_cac_number_non_empty",
            ),
        ]
        indexes = [
            models.Index(fields=["client", "registration_status"]),
            models.Index(fields=["journey_stage"]),
        ]

    def __str__(self) -> str:
        return f"{self.business_name} ({self.get_registration_status_display()})"
