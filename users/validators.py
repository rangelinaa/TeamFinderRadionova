import re

from django.core.exceptions import ValidationError

PHONE_RE = re.compile(r"^(?:\+7|8)\d{10}$")

PHONE_ERROR = "Введите номер телефона в формате 8XXXXXXXXXX или +7XXXXXXXXXX."


def validate_phone(value):
    """Допустимы только форматы 8XXXXXXXXXX и +7XXXXXXXXXX."""
    if value and not PHONE_RE.match(value):
        raise ValidationError(PHONE_ERROR, code="invalid_phone")


def normalize_phone(value):
    value = (value or "").strip()
    if not value:
        return None
    if value.startswith("8"):
        return "+7" + value[1:]
    return value
