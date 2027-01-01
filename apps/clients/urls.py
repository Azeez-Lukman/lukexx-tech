"""Client Portal URL routes (namespace: portal)."""
from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("applications/", views.applications_view, name="applications"),
    path("applications/new/", views.new_application_view, name="new_application"),
    path("applications/<str:ref>/", views.application_detail_view, name="application_detail"),
    path("businesses/", views.businesses_view, name="businesses"),
    path("businesses/<str:biz_id>/", views.business_detail_view, name="business_detail"),
    path("payments/", views.payments_view, name="payments"),
    path("payments/pay/<str:invoice_number>/", views.pay_invoice_view, name="pay_invoice"),
    path("documents/", views.documents_view, name="documents"),
    path("appointments/", views.appointments_view, name="appointments"),
    path("support/", views.support_view, name="support"),
    path("support/<str:ref>/", views.support_detail_view, name="support_detail"),
    path("notifications/", views.notifications_view, name="notifications"),
    path("profile/", views.profile_view, name="profile"),
]
