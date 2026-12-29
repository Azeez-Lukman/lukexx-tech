"""Role-scoped reporting query helpers and safe CSV export."""
import csv
from decimal import Decimal
from django.db.models import Count, Sum
from django.http import HttpResponse

from apps.applications.models import ServiceApplication
from apps.clients.models import ClientProfile
from apps.payments.models import Invoice, Payment


def get_admin_summary_metrics() -> dict:
    total_clients = ClientProfile.objects.count()
    active_apps = ServiceApplication.objects.exclude(
        status__in=[
            ServiceApplication.Status.COMPLETED,
            ServiceApplication.Status.CANCELLED,
            ServiceApplication.Status.REJECTED,
            ServiceApplication.Status.CLOSED,
        ]
    ).count()
    confirmed_revenue = (
        Payment.objects.filter(status=Payment.Status.CONFIRMED).aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )
    outstanding_invoices = Invoice.objects.filter(
        status__in=[Invoice.Status.ISSUED, Invoice.Status.PARTIALLY_PAID]
    ).count()
    apps_by_status = list(
        ServiceApplication.objects.values("status").annotate(count=Count("id")).order_by("status")
    )
    return {
        "total_clients": total_clients,
        "active_applications": active_apps,
        "confirmed_revenue": confirmed_revenue,
        "outstanding_invoices": outstanding_invoices,
        "apps_by_status": apps_by_status,
    }


def export_rows_to_csv(*, filename: str, headers: list[str], rows: list[list]) -> HttpResponse:
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["X-Content-Type-Options"] = "nosniff"
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response
