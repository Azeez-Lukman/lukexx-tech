"""Account registration, email verification, and login helper services."""
from django.core import signing
from django.db import transaction
from django.urls import reverse

from apps.audit.services import log_audit_event
from apps.clients.models import ClientProfile
from apps.notifications.models import NotificationPreference
from apps.notifications.services import notify_user

from .models import User

_VERIFY_SALT = "lukexx-email-verify-v1"
_VERIFY_MAX_AGE_SECONDS = 60 * 60 * 48  # 48 hours


def generate_verification_token(user: User) -> str:
    return signing.dumps({"uid": str(user.id), "email": user.email}, salt=_VERIFY_SALT)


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

    token = generate_verification_token(user)
    verify_path = f"{reverse('accounts:verify_email')}?token={token}"
    notify_user(
        recipient=user,
        title="Verify your email address",
        message=(
            f"Welcome to Lukexx Technology, {user.full_name}.\n\n"
            f"Please verify your email address using this link:\n{verify_path}\n\n"
            "This link expires in 48 hours."
        ),
        event_type="account_verification",
        link_url=verify_path,
        event_key=f"verify:{user.id}",
    )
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
