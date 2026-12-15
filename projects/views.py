from http import HTTPStatus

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
from .service import error_response, get_favorite_ids, projects_with_related


def project_list(request):
    projects = projects_with_related().order_by("-created_at", "-id")
    context = paginate(request, projects)
    context.update(
        {
            "projects": context["page_obj"],
            "favorite_ids": get_favorite_ids(request.user),
        }
    )
    return render(request, "projects/project_list.html", context)


@login_required
def favorite_projects(request):
    projects = (
        projects_with_related().filter(interested_users=request.user).order_by("-created_at", "-id")
    )
    context = paginate(request, projects)
    context.update(
        {
            "projects": context["page_obj"],
            "favorite_ids": get_favorite_ids(request.user),
        }
    )
    return render(request, "projects/favorite_projects.html", context)


def project_detail(request, project_id):
    project = get_object_or_404(projects_with_related(), pk=project_id)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def create_project(request):
    form = ProjectForm(request.POST or None)
    if form.is_valid():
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
    if form.is_valid():
        project = form.save()
        return redirect("projects:detail", project_id=project.pk)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": True})


@require_POST
@json_login_required
def complete_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk:
        return error_response("Завершить проект может только его автор.", HTTPStatus.FORBIDDEN)
    if not project.is_open:
        return error_response("Проект уже завершён.", HTTPStatus.BAD_REQUEST)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})


@require_POST
@json_login_required
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    user = request.user
    if project.owner_id == user.pk:
        return error_response("Автор проекта всегда остаётся его участником.", HTTPStatus.FORBIDDEN)
    if is_participant := project.participants.filter(pk=user.pk).exists():
        project.participants.remove(user)
    else:
        if not project.is_open:
            return error_response(
                "Проект завершён, присоединиться к нему нельзя.", HTTPStatus.BAD_REQUEST
            )
        project.participants.add(user)
    return JsonResponse({"status": "ok", "participant": not is_participant})


@require_POST
@json_login_required
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    user = request.user
    if is_favorite := user.favorites.filter(pk=project.pk).exists():
        user.favorites.remove(project)
    else:
        user.favorites.add(project)
    return JsonResponse({"status": "ok", "favorited": not is_favorite})
