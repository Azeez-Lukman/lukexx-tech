"""Centralised immutable audit logging service.

Sensitive keys (passwords, secrets, tokens, raw NIN values) are automatically scrubbed
before persisting metadata.
"""
from typing import Any

from .models import AuditLog

_SENSITIVE_KEY_FRAGMENTS = ("password", "secret", "token", "nin", "api_key", "authorization", "card")


def _scrub_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    if not metadata:
        return {}
    clean: dict[str, Any] = {}
    for key, value in metadata.items():
        if any(frag in key.lower() for frag in _SENSITIVE_KEY_FRAGMENTS):
            clean[key] = "[REDACTED]"
        elif isinstance(value, dict):
            clean[key] = _scrub_metadata(value)
        else:
            clean[key] = value
    return clean


def log_audit_event(
    *,
    action: str,
    entity_type: str,
    entity_id: str = "",
    actor=None,
    request=None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    ip_address = None
    if request is not None:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip_address = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
        if actor is None and getattr(request, "user", None) and request.user.is_authenticated:
            actor = request.user

    return AuditLog.objects.create(
        actor=actor if (actor is not None and getattr(actor, "is_authenticated", False)) else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        ip_address=ip_address or None,
        metadata=_scrub_metadata(metadata),
    )
