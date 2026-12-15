from django.http import JsonResponse

from .models import Project


def projects_with_related():
    return Project.objects.select_related("owner").prefetch_related("participants")


def get_favorite_ids(user):
    if not user.is_authenticated:
        return set()
    return set(user.favorites.values_list("pk", flat=True))


def error_response(message, status):
    return JsonResponse({"status": "error", "message": message}, status=status)
