"""Authentication views wired to Django auth & email verification services."""
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.audit.services import log_audit_event

from .models import User
from .services import (
    get_post_login_redirect,
    issue_verification_code,
    register_client_account,
    verify_email_code,
    verify_email_token,
)


def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_post_login_redirect(request.user))

    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=email, password=password)
        if user is not None and user.is_active:
            login(request, user)
            # Honour "Keep me signed in" checkbox
            if request.POST.get("remember"):
                request.session.set_expiry(60 * 60 * 24 * 14)  # 14 days
            else:
                request.session.set_expiry(0)  # browser session only
            log_audit_event(action="account.login_success", entity_type="User", entity_id=str(user.id), actor=user, request=request)
            return redirect(get_post_login_redirect(user))
        messages.error(request, "Invalid email address or password.")
        log_audit_event(action="account.login_failed", entity_type="User", entity_id="", request=request, metadata={"email": email})

    return render(request, "authentication/login.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect(get_post_login_redirect(request.user))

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
    submitted = request.method == "POST"
    return render(request, "authentication/password_reset.html", {"submitted": submitted})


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
