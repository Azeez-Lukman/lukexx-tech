"""Admin Dashboard URL routes (namespace: manage)."""
from django.urls import path

from . import views

app_name = "manage"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("clients/", views.clients_view, name="clients"),
    path("services/", views.services_view, name="services"),
    path("applications/", views.applications_view, name="applications"),
    path("businesses/", views.businesses_view, name="businesses"),
    path("payments/", views.payments_view, name="payments"),
    path("documents/", views.documents_view, name="documents"),
    path("tasks/", views.tasks_view, name="tasks"),
    path("support/", views.support_view, name="support"),
    path("content/", views.content_view, name="content"),
    path("reports/", views.reports_view, name="reports"),
    path("settings/", views.settings_view, name="settings"),
]
