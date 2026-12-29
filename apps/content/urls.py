"""Public website URL routes (namespace: public)."""
from django.urls import path

from . import views

app_name = "public"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("about/", views.about_view, name="about"),
    path("services/", views.services_view, name="services"),
    path("services/<slug:slug>/", views.service_detail_view, name="service_detail"),
    path("business-growth/", views.business_growth_view, name="business_growth"),
    path("contact/", views.contact_view, name="contact"),
    path("privacy-policy/", views.privacy_view, name="privacy"),
    path("terms-of-service/", views.terms_view, name="terms"),
]
