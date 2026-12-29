"""Conflict-free appointment scheduling service."""
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.notifications.services import notify_user

from .models import Appointment


@transaction.atomic
def book_appointment(*, client, appointment_type, start_datetime, staff=None, notes: str = "") -> Appointment:
    end_datetime = start_datetime + timedelta(minutes=appointment_type.duration_minutes)

    if staff is not None:
        conflict = Appointment.objects.filter(
            staff=staff,
            status=Appointment.Status.CONFIRMED,
            start_datetime__lt=end_datetime,
            end_datetime__gt=start_datetime,
        ).exists()
        if conflict:
            raise ValidationError("This time slot is no longer available. Please select another slot.")

    appointment = Appointment.objects.create(
        client=client,
        staff=staff,
        appointment_type=appointment_type,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        status=Appointment.Status.CONFIRMED if staff is not None else Appointment.Status.REQUESTED,
        notes=notes.strip(),
    )
    notify_user(
        recipient=client.user,
        title=f"Appointment {appointment.get_status_display()}: {appointment_type.name}",
        message=f"Your appointment for {appointment_type.name} is scheduled for {start_datetime:%d %b %Y, %H:%M}.",
        event_type="appointment_booking",
        link_url="/portal/appointments/",
    )
    return appointment
