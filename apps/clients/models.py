"""Client profile model (apps/clients)."""
import uuid
from django.conf import settings
from django.db import models


class ClientProfile(models.Model):
    """Extended profile details for registered client accounts."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_profile",
    )
    client_reference = models.CharField(max_length=40, unique=True, null=True, blank=True)
    address = models.TextField(blank=True)
    state = models.CharField(max_length=80, blank=True)
    country = models.CharField(max_length=80, default="Nigeria")
    preferred_contact_method = models.CharField(
        max_length=20,
        choices=[("email", "Email"), ("phone", "Phone")],
        default="email",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "clients_profile"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"ClientProfile({self.user.email})"


class StaffProfile(models.Model):
    """Internal profile for Lukexx staff & administrators."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="staff_profile",
    )
    job_title = models.CharField(max_length=120, blank=True)
    department = models.CharField(max_length=120, blank=True)
    is_available_for_appointments = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_staff_profile"
        ordering = ["user__full_name"]

    def __str__(self) -> str:
        return f"StaffProfile({self.user.email})"
