"""Phase 1 authentication UI views (frontend preview only; auth logic wired in Phase 4)."""
from django.shortcuts import render


def login_view(request):
    return render(request, "authentication/login.html")


def register_view(request):
    return render(request, "authentication/register.html")


def password_reset_view(request):
    submitted = request.method == "POST"
    return render(request, "authentication/password_reset.html", {"submitted": submitted})


def verify_email_view(request):
    return render(request, "authentication/verify_email.html")
