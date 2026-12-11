from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from team_finder.pagination import paginate

from .decorators import json_login_required
from .forms import ProjectForm
from .models import Project


def _projects_with_related():
    return Project.objects.select_related("owner").prefetch_related("participants")


def _favorite_ids(user):
    if not user.is_authenticated:
        return set()
    return set(user.favorites.values_list("pk", flat=True))


def _error(message, status):
    return JsonResponse({"status": "error", "message": message}, status=status)


def project_list(request):
    projects = _projects_with_related().order_by("-created_at", "-id")
    context = paginate(request, projects)
    context.update(
        {
            "projects": context["page_obj"],
            "favorite_ids": _favorite_ids(request.user),
        }
    )
    return render(request, "projects/project_list.html", context)


@login_required
def favorite_projects(request):
    projects = (
        _projects_with_related()
        .filter(interested_users=request.user)
        .order_by("-created_at", "-id")
    )
    context = paginate(request, projects)
    context.update(
        {
            "projects": context["page_obj"],
            "favorite_ids": _favorite_ids(request.user),
        }
    )
    return render(request, "projects/favorite_projects.html", context)


def project_detail(request, project_id):
    project = get_object_or_404(_projects_with_related(), pk=project_id)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def create_project(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
        return redirect("projects:detail", project_id=project.pk)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": False})


@login_required
def edit_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk:
        raise PermissionDenied
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        project = form.save()
        return redirect("projects:detail", project_id=project.pk)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": True})


@require_POST
@json_login_required
def complete_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk:
        return _error("Завершить проект может только его автор.", 403)
    if not project.is_open:
        return _error("Проект уже завершён.", 400)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})


@require_POST
@json_login_required
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    user = request.user
    if project.owner_id == user.pk:
        return _error("Автор проекта всегда остаётся его участником.", 403)
    if project.participants.filter(pk=user.pk).exists():
        project.participants.remove(user)
        participant = False
    else:
        if not project.is_open:
            return _error("Проект завершён, присоединиться к нему нельзя.", 400)
        project.participants.add(user)
        participant = True
    return JsonResponse({"status": "ok", "participant": participant})


@require_POST
@json_login_required
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    user = request.user
    if user.favorites.filter(pk=project.pk).exists():
        user.favorites.remove(project)
        favorited = False
    else:
        user.favorites.add(project)
        favorited = True
    return JsonResponse({"status": "ok", "favorited": favorited})
