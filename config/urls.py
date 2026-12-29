"""Root URL configuration for Lukexx Technology Digital Business Platform.

Namespaces follow Technical Architecture Section 6:
- public:   /
- accounts: /accounts/
- portal:   /portal/
- manage:   /manage/
"""
from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from apps.documents.views import download_private_document


def health_check(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health_check, name="health_check"),
    path("documents/<uuid:document_id>/download/", download_private_document, name="download_private_document"),
    path("", include(("apps.content.urls", "public"), namespace="public")),
    path("accounts/", include(("apps.accounts.urls", "accounts"), namespace="accounts")),
    path("portal/", include(("apps.clients.urls", "portal"), namespace="portal")),
    path("manage/", include(("apps.reporting.urls", "manage"), namespace="manage")),
    path(settings.DJANGO_ADMIN_URL, admin.site.urls),
]
