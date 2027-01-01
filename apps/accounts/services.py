"""Account registration, 6-digit email verification code, and login helper services."""
import secrets
from datetime import timedelta

from django.core import signing
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.clients.models import ClientProfile
from apps.notifications.models import NotificationPreference
from apps.notifications.services import notify_user

from .models import EmailVerificationCode, User

_VERIFY_SALT = "lukexx-email-verify-v1"
_VERIFY_MAX_AGE_SECONDS = 60 * 60 * 48  # 48 hours (legacy link helper)
_CODE_EXPIRY_MINUTES = 15


def generate_verification_token(user: User) -> str:
    """Signed link token helper (kept for compatibility)."""
    return signing.dumps({"uid": str(user.id), "email": user.email}, salt=_VERIFY_SALT)


def issue_verification_code(user: User) -> str:
    """Create and email a fresh single-use 6-digit verification code (15 min expiry)."""
    from django.template.loader import render_to_string

    # Invalidate prior unused codes for this user
    EmailVerificationCode.objects.filter(user=user, is_used=False).update(is_used=True)
    code = f"{secrets.randbelow(1_000_000):06d}"
    EmailVerificationCode.objects.create(
        user=user,
        code=code,
        expires_at=timezone.now() + timedelta(minutes=_CODE_EXPIRY_MINUTES),
    )
    html_body = render_to_string(
        "emails/verification_code.html",
        {
            "full_name": user.full_name,
            "code": code,
            "expiry_minutes": _CODE_EXPIRY_MINUTES,
        },
    )
    notify_user(
        recipient=user,
        title="Your verification code",
        message=(
            f"Hello {user.full_name},\n\n"
            f"Your 6-digit email verification code is: {code}\n\n"
            f"This code expires in {_CODE_EXPIRY_MINUTES} minutes. "
            "If you did not create this account, please ignore this message.\n\n"
            "Lukexx Business and Technology Limited"
        ),
        html_message=html_body,
        event_type="account_verification_code",
        link_url=reverse("accounts:verify_email"),
    )
    return code


def verify_email_code(*, email: str, code: str) -> User | None:
    """Validate and consume a 6-digit verification code."""
    clean_email = (email or "").strip().lower()
    clean_code = (code or "").strip()
    if not clean_email or len(clean_code) != 6 or not clean_code.isdigit():
        return None

    record = (
        EmailVerificationCode.objects.select_related("user")
        .filter(
            user__email=clean_email,
            code=clean_code,
            is_used=False,
            expires_at__gte=timezone.now(),
        )
        .first()
    )
    if not record:
        return None

    record.is_used = True
    record.save(update_fields=["is_used"])
    user = record.user
    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified", "updated_at"])
        log_audit_event(action="account.email_verified", entity_type="User", entity_id=str(user.id), actor=user)
    return user


@transaction.atomic
def register_client_account(*, full_name: str, email: str, phone_number: str, password: str, request=None) -> User:
    user = User.objects.create_user(
        email=email,
        password=password,
        full_name=full_name.strip(),
        phone_number=phone_number.strip(),
        role=User.Role.CLIENT,
        email_verified=False,
    )
    ClientProfile.objects.create(user=user)
    NotificationPreference.objects.create(user=user)

    issue_verification_code(user)
    log_audit_event(
        action="account.registered",
        entity_type="User",
        entity_id=str(user.id),
        actor=user,
        request=request,
        metadata={"role": user.role},
    )
    return user


def verify_email_token(token: str) -> User | None:
    try:
        payload = signing.loads(token, salt=_VERIFY_SALT, max_age=_VERIFY_MAX_AGE_SECONDS)
    except signing.BadSignature:
        return None
    user = User.objects.filter(id=payload.get("uid"), email=payload.get("email")).first()
    if user and not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified", "updated_at"])
        log_audit_event(action="account.email_verified", entity_type="User", entity_id=str(user.id), actor=user)
    return user


def get_post_login_redirect(user: User) -> str:
    if user.is_superuser or user.role in {User.Role.SUPER_ADMIN, User.Role.STAFF}:
        return reverse("manage:overview")
    return reverse("portal:overview")


def issue_password_reset(user: User, request=None) -> str:
    """Send a single-use, time-limited password reset email (HTML + plain-text)."""
    from django.contrib.auth.tokens import default_token_generator
    from django.template.loader import render_to_string
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    path = reverse("accounts:password_reset_confirm", args=[uidb64, token])
    reset_url = request.build_absolute_uri(path) if request is not None else path

    html_body = render_to_string(
        "emails/password_reset.html",
        {
            "full_name": user.full_name,
            "reset_url": reset_url,
        },
    )
    notify_user(
        recipient=user,
        title="Reset your password",
        message=(
            f"Hello {user.full_name or 'there'},\n\n"
            f"We received a request to reset the password for your Lukexx Technology account.\n\n"
            f"Use this single-use link to choose a new password:\n{reset_url}\n\n"
            "If you did not request this, you can safely ignore this email.\n\n"
            "Lukexx Business and Technology Limited"
        ),
        html_message=html_body,
        event_type="account_password_reset",
        link_url=path,
    )
    log_audit_event(
        action="account.password_reset_requested",
        entity_type="User",
        entity_id=str(user.id),
        actor=user,
        request=request,
    )
    return reset_url


def get_user_from_reset_token(uidb64: str, token: str) -> User | None:
    """Validate uidb64 + Django token and return the matching active user or None."""
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_str
    from django.utils.http import urlsafe_base64_decode

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.filter(pk=uid, is_active=True).first()
    except (TypeError, ValueError, OverflowError):
        return None
    if user and default_token_generator.check_token(user, token):
        return user
    return None
