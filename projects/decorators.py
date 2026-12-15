from functools import wraps
from http import HTTPStatus

from django.http import JsonResponse


def json_login_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"status": "error", "message": "Войдите в аккаунт или зарегистрируйтесь."},
                status=HTTPStatus.UNAUTHORIZED,
            )
        return view(request, *args, **kwargs)

    return wrapper
