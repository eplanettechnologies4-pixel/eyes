from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.core.audit import log_audit
from .forms import LoginForm, ProfileUpdateForm, StyledPasswordChangeForm
from .services import record_access_log


def login_view(request):
    if request.user.is_authenticated:
        return redirect(request.user.get_landing_url())

    next_url = request.GET.get("next") or request.POST.get("next") or ""
    form = LoginForm(request=request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        if not form.cleaned_data.get("remember_me"):
            request.session.set_expiry(0)
        record_access_log(user, "login", request=request)
        log_audit(action="login", model="User", object_id=str(user.pk), user=user, clinic=user.clinic)
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect(user.get_landing_url())

    return render(request, "auth/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        record_access_log(request.user, "logout", request=request)
        log_audit(
            action="logout",
            model="User",
            object_id=str(request.user.pk),
            user=request.user,
            clinic=request.user.clinic,
        )
    logout(request)
    return redirect("accounts:login")


@login_required
def profile_view(request):
    user = request.user
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST)
        if form.is_valid():
            for field in ("first_name", "last_name", "email", "phone", "designation"):
                setattr(user, field, form.cleaned_data[field])
            user.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("accounts:profile")
    else:
        form = ProfileUpdateForm(
            initial={
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone": user.phone,
                "designation": user.designation,
            }
        )
    return render(request, "auth/profile.html", {"form": form})


@login_required
def change_password_view(request):
    if request.method == "POST":
        form = StyledPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            log_audit(action="change_password", model="User", object_id=str(user.pk), user=user)
            messages.success(request, "Password changed successfully.")
            return redirect("accounts:profile")
    else:
        form = StyledPasswordChangeForm(request.user)
    return render(request, "auth/change_password.html", {"form": form})
