import uuid
from pathlib import Path

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from team_finder.validators import validate_github_url

from .avatars import generate_avatar
from .validators import normalize_phone, validate_phone


def user_avatar_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"avatars/{uuid.uuid4()}{extension}"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Не указан адрес электронной почты.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields["is_staff"] is not True:
            raise ValueError("У суперпользователя должно быть is_staff=True.")
        if extra_fields["is_superuser"] is not True:
            raise ValueError("У суперпользователя должно быть is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(
        "Адрес электронной почты",
        unique=True,
        error_messages={"unique": "Пользователь с таким адресом электронной почты уже существует."},
    )
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to=user_avatar_path)
    phone = models.CharField(
        "Телефон",
        max_length=12,
        unique=True,
        null=True,
        blank=True,
        validators=[validate_phone],
        error_messages={"unique": "Пользователь с таким номером телефона уже существует."},
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True, validators=[validate_github_url])
    about = models.TextField("О себе", max_length=256, blank=True)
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
