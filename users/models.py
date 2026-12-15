from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from team_finder.constants import (
    USER_ABOUT_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_PHONE_MAX_LENGTH,
    USER_SURNAME_MAX_LENGTH,
)
from team_finder.validators import validate_github_url

from .avatars import generate_avatar
from .managers import UserManager
from .service import user_avatar_path
from .validators import normalize_phone, validate_phone


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(
        "Адрес электронной почты",
        unique=True,
        error_messages={"unique": "Пользователь с таким адресом электронной почты уже существует."},
    )
    name = models.CharField("Имя", max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=USER_SURNAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", upload_to=user_avatar_path)
    phone = models.CharField(
        "Телефон",
        max_length=USER_PHONE_MAX_LENGTH,
        unique=True,
        null=True,
        blank=True,
        validators=[validate_phone],
        error_messages={"unique": "Пользователь с таким номером телефона уже существует."},
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True, validators=[validate_github_url])
    about = models.TextField("О себе", max_length=USER_ABOUT_MAX_LENGTH, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Администратор", default=False)
    favorites = models.ManyToManyField(
        "projects.Project",
        verbose_name="Избранные проекты",
        related_name="interested_users",
        blank=True,
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.name} {self.surname}".strip() or self.email

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self):
        return self.name

    def clean(self):
        super().clean()
        self.email = self.__class__.objects.normalize_email(self.email).lower()
        self.phone = normalize_phone(self.phone)

    def save(self, *args, **kwargs):
        if not self.avatar:
            self.avatar.save("avatar.png", generate_avatar(self.name), save=False)
        super().save(*args, **kwargs)
