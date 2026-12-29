"""Server-side RBAC decorators and helpers (never rely on hiding UI links)."""
from functools import wraps
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from .models import User


def is_admin_or_staff(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.role in {User.Role.SUPER_ADMIN, User.Role.STAFF})
    )


def client_required(view_func):
    """Require an authenticated Client (or Super Admin) session."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url="accounts:login")
        if request.user.role != User.Role.CLIENT and not request.user.is_superuser:
            raise PermissionDenied("Client portal access required.")
        return view_func(request, *args, **kwargs)
    return _wrapped


def staff_required(perm: str | None = None):
    """Require authenticated Staff/Super Admin and optional explicit Django permission."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), login_url="accounts:login")
            if not is_admin_or_staff(request.user):
                raise PermissionDenied("Administrative access required.")
            if perm and not (request.user.is_superuser or request.user.has_perm(perm)):
                raise PermissionDenied("You do not have permission for this action.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def super_admin_required(view_func):
    """Restrict access strictly to Super Administrators."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url="accounts:login")
        if not (request.user.is_superuser or request.user.role == User.Role.SUPER_ADMIN):
            raise PermissionDenied("Super Administrator access required.")
        return view_func(request, *args, **kwargs)
    return _wrapped
