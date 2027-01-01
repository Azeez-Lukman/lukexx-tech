"""Authentication views wired to Django auth & email verification services."""
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.audit.services import log_audit_event

from .models import TOTPDevice, User
from .security import clear_failed_logins, is_login_rate_limited, record_failed_login
from .services import (
    get_post_login_redirect,
    get_user_from_reset_token,
    issue_password_reset,
    issue_verification_code,
    register_client_account,
    verify_email_code,
    verify_email_token,
)
from .totp import verify_totp_code


def _safe_next_url(request, candidate: str | None) -> str | None:
    from django.utils.http import url_has_allowed_host_and_scheme

    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return None


def _finalize_login(request, user: User, remember: bool) -> str:
    login(request, user)
    if remember:
        request.session.set_expiry(60 * 60 * 24 * 14)  # 14 days
    else:
        request.session.set_expiry(0)  # browser session only
    clear_failed_logins(request, user.email)
    log_audit_event(action="account.login_success", entity_type="User", entity_id=str(user.id), actor=user, request=request)
    pending_next = _safe_next_url(request, request.session.pop("pending_next_url", None))
    if pending_next and user.role == User.Role.CLIENT:
        return pending_next
    return get_post_login_redirect(user)


def login_view(request):
    if request.user.is_authenticated:
        next_url = _safe_next_url(request, request.GET.get("next"))
        return redirect(next_url or get_post_login_redirect(request.user))

    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password") or ""
        remember = bool(request.POST.get("remember"))
        post_next = _safe_next_url(request, request.POST.get("next") or request.GET.get("next"))
        if post_next:
            request.session["pending_next_url"] = post_next

        if is_login_rate_limited(request, email):
            messages.error(request, "Too many failed sign-in attempts. Please wait 15 minutes and try again.")
            log_audit_event(
                action="account.login_rate_limited",
                entity_type="User",
                entity_id="",
                request=request,
                metadata={"email": email},
            )
            return render(request, "authentication/login.html")

        user = authenticate(request, username=email, password=password)
        if user is not None and user.is_active:
            totp_device = TOTPDevice.objects.filter(user=user, is_confirmed=True).first()
            if totp_device:
                # Hold pending login in session until TOTP code is verified
                request.session["pending_2fa_user_id"] = str(user.id)
                request.session["pending_2fa_remember"] = remember
                return redirect("accounts:two_factor_verify")
            return redirect(_finalize_login(request, user, remember))

        record_failed_login(request, email)
        messages.error(request, "Invalid email address or password.")
        log_audit_event(action="account.login_failed", entity_type="User", entity_id="", request=request, metadata={"email": email})

    return render(request, "authentication/login.html")


def two_factor_verify_view(request):
    pending_user_id = request.session.get("pending_2fa_user_id")
    if not pending_user_id:
        return redirect("accounts:login")

    user = User.objects.filter(id=pending_user_id, is_active=True).first()
    totp_device = TOTPDevice.objects.filter(user=user, is_confirmed=True).first() if user else None
    if not user or not totp_device:
        request.session.pop("pending_2fa_user_id", None)
        request.session.pop("pending_2fa_remember", None)
        return redirect("accounts:login")

    if request.method == "POST":
        if is_login_rate_limited(request, user.email):
            messages.error(request, "Too many failed verification attempts. Please wait 15 minutes and try again.")
            return redirect("accounts:login")

        code = (request.POST.get("code") or "").strip()
        is_valid, matched_step = verify_totp_code(
            totp_device.secret,
            code,
            last_used_timestep=totp_device.last_used_timestep,
        )
        if is_valid:
            totp_device.last_used_timestep = matched_step
            totp_device.save(update_fields=["last_used_timestep"])
            remember = bool(request.session.pop("pending_2fa_remember", False))
            request.session.pop("pending_2fa_user_id", None)
            return redirect(_finalize_login(request, user, remember))

        record_failed_login(request, user.email)
        messages.error(request, "Invalid authenticator code. Please try again.")
        log_audit_event(
            action="account.2fa_failed",
            entity_type="User",
            entity_id=str(user.id),
            actor=user,
            request=request,
        )

    return render(request, "authentication/two_factor_verify.html")


def register_view(request):
    if request.user.is_authenticated:
        next_url = _safe_next_url(request, request.GET.get("next"))
        return redirect(next_url or get_post_login_redirect(request.user))

    incoming_next = _safe_next_url(request, request.GET.get("next"))
    if incoming_next:
        request.session["pending_next_url"] = incoming_next

    if request.method == "POST":
        full_name = (request.POST.get("full_name") or "").strip()
        email = (request.POST.get("email") or "").strip().lower()
        phone = (request.POST.get("phone") or "").strip()
        password = request.POST.get("password") or ""
        password_confirm = request.POST.get("password_confirm") or ""

        if password != password_confirm:
            messages.error(request, "Passwords do not match.")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "An account with this email address already exists.")
        else:
            try:
                validate_password(password)
                register_client_account(
                    full_name=full_name,
                    email=email,
                    phone_number=phone,
                    password=password,
                    request=request,
                )
                request.session["pending_verify_email"] = email
                messages.success(request, "Account created! Enter the 6-digit verification code sent to your email.")
                return redirect("accounts:verify_email")
            except ValidationError as exc:
                for err in exc.messages:
                    messages.error(request, err)

    return render(request, "authentication/register.html")


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        log_audit_event(action="account.logout", entity_type="User", entity_id=str(request.user.id), actor=request.user, request=request)
    logout(request)
    return redirect("public:home")


def password_reset_view(request):
    # Never reveal whether an email belongs to an account.
    submitted = False
    if request.method == "POST":
        submitted = True
        email = (request.POST.get("email") or "").strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            issue_password_reset(user, request=request)
    return render(request, "authentication/password_reset.html", {"submitted": submitted})


def password_reset_confirm_view(request, uidb64: str, token: str):
    user = get_user_from_reset_token(uidb64, token)
    if user is None:
        return render(request, "authentication/password_reset_confirm.html", {"validlink": False})

    if request.method == "POST":
        password = request.POST.get("password") or ""
        password_confirm = request.POST.get("password_confirm") or ""
        if password != password_confirm:
            messages.error(request, "Passwords do not match.")
        else:
            try:
                validate_password(password, user=user)
                user.set_password(password)
                user.save(update_fields=["password", "updated_at"])
                clear_failed_logins(request, user.email)
                log_audit_event(
                    action="account.password_reset_completed",
                    entity_type="User",
                    entity_id=str(user.id),
                    actor=user,
                    request=request,
                )
                messages.success(request, "Your password has been updated. You can now sign in.")
                return redirect("accounts:login")
            except ValidationError as exc:
                for err in exc.messages:
                    messages.error(request, err)

    return render(request, "authentication/password_reset_confirm.html", {"validlink": True})


def verify_email_view(request):
    from .models import EmailVerificationCode

    # Legacy signed link support
    token = request.GET.get("token")
    if token:
        user = verify_email_token(token)
        if user:
            messages.success(request, "Your email has been verified. You can now sign in.")
            return redirect("accounts:login")
        messages.error(request, "This verification link is invalid or has expired.")

    pending_email = request.session.get("pending_verify_email", "")

    if request.method == "POST":
        email = (request.POST.get("email") or pending_email).strip().lower()
        code = (request.POST.get("code") or "").strip()
        user = verify_email_code(email=email, code=code)
        if user:
            request.session.pop("pending_verify_email", None)
            messages.success(request, "Your email has been verified! You can now sign in.")
            return redirect("accounts:login")
        messages.error(request, "Invalid or expired 6-digit code. Please check your code and try again.")
        pending_email = email

    expires_at_ms = None
    if pending_email:
        latest_code = (
            EmailVerificationCode.objects.filter(user__email=pending_email, is_used=False)
            .order_by("-created_at")
            .first()
        )
        if latest_code:
            expires_at_ms = int(latest_code.expires_at.timestamp() * 1000)

    return render(
        request,
        "authentication/verify_email.html",
        {"pending_email": pending_email, "expires_at_ms": expires_at_ms},
    )


@require_POST
def resend_verification_view(request):
    email = (request.POST.get("email") or request.session.get("pending_verify_email") or "").strip().lower()
    user = User.objects.filter(email=email, email_verified=False, is_active=True).first()
    if user:
        issue_verification_code(user)
        request.session["pending_verify_email"] = email
    messages.success(request, "If an unverified account matches that email, a new 6-digit code has been sent.")
    return redirect("accounts:verify_email")
