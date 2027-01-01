"""Development settings — local use only."""
from .base import *  # noqa: F401, F403
import os

DEBUG = True
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-insecure-key-change-before-production"
)
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
