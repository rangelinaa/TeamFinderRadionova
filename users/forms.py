from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from team_finder.constants import (
    ALLOWED_AVATAR_FORMATS,
    MAX_AVATAR_SIZE,
    PHONE_ERROR,
    USER_ABOUT_MAX_LENGTH,
)

from .models import User
from .validators import normalize_phone, validate_phone


class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                User._meta.get_field("email").error_messages["unique"], code="unique"
            )
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        if password:
            candidate = User(
                name=cleaned_data.get("name", ""),
                surname=cleaned_data.get("surname", ""),
                email=cleaned_data.get("email", ""),
            )
            try:
                validate_password(password, candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="Электронная почта",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    error_message = "Неверный имейл или пароль"

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user = None

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")
        if email and password:
            self.user = authenticate(self.request, email=email.strip().lower(), password=password)
            if self.user is None:
                raise ValidationError(self.error_message, code="invalid_login")
        return cleaned_data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")
        widgets = {
            "avatar": forms.FileInput(
                attrs={"accept": "image/png,image/jpeg,image/gif,image/webp"}
            ),
            "about": forms.Textarea(attrs={"rows": 3, "maxlength": USER_ABOUT_MAX_LENGTH}),
            "phone": forms.TextInput(attrs={"placeholder": "+7XXXXXXXXXX", "type": "tel"}),
            "github_url": forms.URLInput(attrs={"placeholder": "https://github.com/username"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._old_avatar_name = self.instance.avatar.name if self.instance.pk else None

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if isinstance(avatar, UploadedFile):
            if avatar.size > MAX_AVATAR_SIZE:
                raise ValidationError("Размер аватарки не должен превышать 5 МБ.")
            if avatar.image.format not in ALLOWED_AVATAR_FORMATS:
                raise ValidationError("Допустимые форматы аватарки: JPEG, PNG, GIF, WEBP.")
        return avatar

    def clean_phone(self):
        phone = (self.cleaned_data.get("phone") or "").strip()
        if phone:
            try:
                validate_phone(phone)
            except ValidationError:
                raise ValidationError(PHONE_ERROR, code="invalid_phone")
        phone = normalize_phone(phone)
        if phone and User.objects.filter(phone=phone).exclude(pk=self.instance.pk).exists():
            raise ValidationError(
                User._meta.get_field("phone").error_messages["unique"], code="unique"
            )
        return phone

    def save(self, commit=True):
        user = super().save(commit=commit)
        if (
            commit
            and "avatar" in self.changed_data
            and self._old_avatar_name
            and self._old_avatar_name != user.avatar.name
        ):
            user.avatar.storage.delete(self._old_avatar_name)
        return user


class AdminUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname")


class AdminUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"
