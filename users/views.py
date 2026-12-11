from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from team_finder.pagination import paginate

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import User

USER_FILTERS = {
    # Авторы проектов, добавленных мной в «Избранное».
    "owners-of-favorite-projects": lambda me: User.objects.filter(
        owned_projects__interested_users=me
    ),
    # Авторы проектов, в которых я участвую.
    "owners-of-participating-projects": lambda me: User.objects.filter(
        owned_projects__participants=me
    ).exclude(pk=me.pk),
    # Пользователи, добавившие мои проекты в «Избранное».
    "interested-in-my-projects": lambda me: User.objects.filter(favorites__owner=me),
    # Участники моих проектов.
    "participants-of-my-projects": lambda me: User.objects.filter(
        participated_projects__owner=me
    ).exclude(pk=me.pk),
}


def register_view(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = LoginForm(request.POST or None, request=request)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:list")


def user_list(request):
    users = User.objects.all()
    active_filter = None
    # Фильтры доступны только авторизованным пользователям.
    if request.user.is_authenticated:
        requested_filter = request.GET.get("filter")
        if requested_filter in USER_FILTERS:
            active_filter = requested_filter
            users = USER_FILTERS[active_filter](request.user).distinct()
    context = paginate(request, users.order_by("-id"))
    context.update(
        {
            "participants": context["page_obj"],
            "active_filter": active_filter,
        }
    )
    return render(request, "users/participants.html", context)


def user_detail(request, user_id):
    profile_user = get_object_or_404(User, pk=user_id)
    return render(request, "users/user-details.html", {"user": profile_user})


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        return redirect("users:detail", user_id=user.pk)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", user_id=user.pk)
    return render(request, "users/change_password.html", {"form": form})
