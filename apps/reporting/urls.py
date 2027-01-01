"""Admin Dashboard URL routes (namespace: manage)."""
from django.urls import path

from . import views

app_name = "manage"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("clients/", views.clients_view, name="clients"),
    path("services/", views.services_view, name="services"),
    path("services/<slug:slug>/", views.service_edit_view, name="service_edit"),
    path("applications/", views.applications_view, name="applications"),
    path("applications/<str:ref>/", views.application_process_view, name="application_process"),
    path("businesses/", views.businesses_view, name="businesses"),
    path("payments/", views.payments_view, name="payments"),
    path("payments/<uuid:payment_id>/verify/", views.payment_verify_view, name="payment_verify"),
    path("documents/", views.documents_view, name="documents"),
    path("documents/<uuid:document_id>/review/", views.document_review_view, name="document_review"),
    path("tasks/", views.tasks_view, name="tasks"),
    path("support/", views.support_view, name="support"),
    path("support/<str:ref>/", views.support_detail_view, name="support_detail"),
    path("content/", views.content_view, name="content"),
    path("reports/", views.reports_view, name="reports"),
    path("reports/export/<str:report_kind>/", views.export_report_csv, name="export_report"),
    path("settings/", views.settings_view, name="settings"),
    path("settings/2fa/", views.two_factor_setup_view, name="two_factor_setup"),
]
