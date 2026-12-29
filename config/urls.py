"""Root URL configuration for Lukexx Technology Digital Business Platform."""
from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.urls import path


def health_check(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health_check, name="health_check"),
    path(settings.DJANGO_ADMIN_URL, admin.site.urls),
]
