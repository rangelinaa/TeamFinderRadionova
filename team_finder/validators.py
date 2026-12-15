from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

from .constants import GITHUB_HOSTS

_url_validator = URLValidator(schemes=["http", "https"])


def validate_github_url(value):
    if not value:
        return
    _url_validator(value)
    hostname = (urlparse(value).hostname or "").lower()
    if hostname not in GITHUB_HOSTS:
        raise ValidationError(
            "Ссылка должна вести на GitHub (https://github.com/...).",
            code="not_github",
        )
