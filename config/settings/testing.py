"""Isolated automated test settings (uses in-memory SQLite; never for production)."""
from .base import *  # noqa: F401, F403

DEBUG = False
SECRET_KEY = "automated-test-suite-only-key"
ALLOWED_HOSTS = ["testserver", "127.0.0.1", "localhost"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
