"""Phase 0 foundation smoke tests (run once Django virtual environment is installed)."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class FoundationSmokeTests(TestCase):
    def test_custom_user_model_is_configured(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
        user_model = get_user_model()
        self.assertEqual(user_model.USERNAME_FIELD, "email")

    def test_health_check_endpoint(self):
        response = self.client.get(reverse("health_check"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"status": "ok"})
