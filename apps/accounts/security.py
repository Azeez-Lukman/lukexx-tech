"""Brute-force login rate limiting using Django cache."""
import hashlib
from django.core.cache import cache

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 60 * 15  # 15 minutes


def _get_client_ip(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() if forwarded else (request.META.get("REMOTE_ADDR") or "unknown")


def _rate_limit_key(request, email: str) -> str:
    raw = f"{_get_client_ip(request)}|{(email or '').strip().lower()}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
    return f"lukexx:login_fail:{digest}"


def is_login_rate_limited(request, email: str) -> bool:
    return cache.get(_rate_limit_key(request, email), 0) >= MAX_LOGIN_ATTEMPTS


def record_failed_login(request, email: str) -> int:
    key = _rate_limit_key(request, email)
    attempts = cache.get(key, 0) + 1
    cache.set(key, attempts, timeout=LOCKOUT_SECONDS)
    return attempts


def clear_failed_logins(request, email: str) -> None:
    cache.delete(_rate_limit_key(request, email))
