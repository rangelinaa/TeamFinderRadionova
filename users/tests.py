from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from projects.models import Project
from team_finder.test_utils import TempMediaMixin

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import User


def make_user(email="user@example.com", name="Иван", surname="Петров", password="pass12345", **kw):
    return User.objects.create_user(
        email=email, password=password, name=name, surname=surname, **kw
    )


def image_file(fmt="PNG", name="avatar.png", size=(20, 20)):
    buffer = BytesIO()
    Image.new("RGB", size, "red").save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue())


class UserModelTests(TempMediaMixin, TestCase):
    def test_avatar_generated_on_create(self):
        user = make_user()
        self.assertTrue(user.avatar)
        with Image.open(user.avatar.path) as img:
            self.assertEqual(img.format, "PNG")
            self.assertEqual(img.size[0], img.size[1])

    def test_email_is_login_and_lowercased(self):
        user = make_user(email="Mixed@Example.COM")
        self.assertEqual(user.email, "mixed@example.com")
        self.assertEqual(User.USERNAME_FIELD, "email")

    def test_superuser(self):
        admin = User.objects.create_superuser(
            email="a@example.com", password="x12345678", name="А", surname="Б"
        )
        self.assertTrue(admin.is_staff and admin.is_superuser)

    def test_phone_normalized_in_clean(self):
        user = make_user(phone="89991112233")
        user.clean()
        self.assertEqual(user.phone, "+79991112233")


class RegisterFormTests(TempMediaMixin, TestCase):
    def data(self, **extra):
        data = {
            "name": "Анна",
            "surname": "Иванова",
            "email": "anna@example.com",
            "password": "pass12345",
        }
        data.update(extra)
        return data

    def test_valid(self):
        form = RegisterForm(self.data())
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertTrue(user.check_password("pass12345"))
        self.assertTrue(user.avatar)

    def test_required_fields(self):
        form = RegisterForm({})
        self.assertFalse(form.is_valid())
        for field in ("name", "surname", "email", "password"):
            self.assertIn(field, form.errors)

    def test_email_unique_case_insensitive(self):
        make_user(email="anna@example.com")
        form = RegisterForm(self.data(email="ANNA@example.com"))
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


class LoginFormTests(TempMediaMixin, TestCase):
    def test_wrong_credentials(self):
        make_user()
        form = LoginForm({"email": "user@example.com", "password": "bad"})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.non_field_errors(), ["Неверный имейл или пароль"])

    def test_inactive_user_cannot_login(self):
        make_user(is_active=False)
        form = LoginForm({"email": "user@example.com", "password": "pass12345"})
        self.assertFalse(form.is_valid())


class ProfileFormTests(TempMediaMixin, TestCase):
    def setUp(self):
        self.user = make_user()

    def form(self, **extra):
        data = {"name": "Иван", "surname": "Петров", "about": "", "phone": "", "github_url": ""}
        data.update(extra)
        return ProfileForm(data, instance=self.user)

    def test_phone_formats(self):
        for raw in ("89991112233", "+79991112233"):
            form = self.form(phone=raw)
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data["phone"], "+79991112233")

    def test_invalid_phone(self):
        for raw in ("12345", "+7999111223", "8999111223344", "+89991112233", "abc"):
            self.assertIn("phone", self.form(phone=raw).errors, raw)

    def test_phone_unique_across_formats(self):
        make_user(email="other@example.com", phone="+79991112233")
        self.assertIn("phone", self.form(phone="89991112233").errors)

    def test_empty_phones_do_not_conflict(self):
        make_user(email="other@example.com")
        self.assertTrue(self.form(phone="").is_valid())

    def test_github_url(self):
        self.assertTrue(self.form(github_url="https://github.com/user").is_valid())
        for bad in (
            "not a url",
            "https://gitlab.com/user",
            "https://github.com.evil.io/x",
            "https://evilgithub.com/x",
            "ftp://github.com/x",
        ):
            self.assertIn("github_url", self.form(github_url=bad).errors, bad)

    def test_about_max_length(self):
        self.assertIn("about", self.form(about="я" * 257).errors)

    def test_avatar_must_be_image(self):
        bad = SimpleUploadedFile("a.png", b"not an image")
        form = ProfileForm(
            {"name": "Иван", "surname": "Петров"}, {"avatar": bad}, instance=self.user
        )
        self.assertIn("avatar", form.errors)

    def test_avatar_replaced_and_old_file_removed(self):
        old_path = self.user.avatar.path
        form = ProfileForm(
            {"name": "Иван", "surname": "Петров"},
            {"avatar": image_file()},
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertNotEqual(user.avatar.path, old_path)
        import os

        self.assertFalse(os.path.exists(old_path))
        self.assertTrue(os.path.exists(user.avatar.path))


class AuthViewTests(TempMediaMixin, TestCase):
    def test_register_get_and_post(self):
        response = self.client.get(reverse("users:register"))
        self.assertTemplateUsed(response, "users/register.html")
        self.assertIn("form", response.context)
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Анна",
                "surname": "Иванова",
                "email": "a@example.com",
                "password": "pass12345",
            },
        )
        self.assertRedirects(response, reverse("users:login"))
        self.assertTrue(User.objects.filter(email="a@example.com").exists())

    def test_register_invalid_rerenders(self):
        response = self.client.post(reverse("users:register"), {"name": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)

    def test_login_success_and_failure(self):
        make_user()
        response = self.client.post(
            reverse("users:login"), {"email": "user@example.com", "password": "bad"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверный имейл или пароль")
        response = self.client.post(
            reverse("users:login"), {"email": "user@example.com", "password": "pass12345"}
        )
        self.assertRedirects(response, reverse("projects:list"))

    def test_login_next_param_safe(self):
        make_user()
        url = reverse("users:login") + "?next=https://evil.example/"
        response = self.client.post(url, {"email": "user@example.com", "password": "pass12345"})
        self.assertRedirects(response, reverse("projects:list"))

    def test_logout_get(self):
        user = make_user()
        self.client.force_login(user)
        response = self.client.get(reverse("users:logout"))
        self.assertRedirects(response, reverse("projects:list"))
        self.assertNotIn("_auth_user_id", self.client.session)


class ProfileViewTests(TempMediaMixin, TestCase):
    def setUp(self):
        self.user = make_user()

    def test_detail_context_and_404(self):
        response = self.client.get(reverse("users:detail", args=[self.user.pk]))
        self.assertTemplateUsed(response, "users/user-details.html")
        self.assertEqual(response.context["user"], self.user)
        self.assertEqual(self.client.get(reverse("users:detail", args=[9999])).status_code, 404)

    def test_edit_requires_login(self):
        response = self.client.get(reverse("users:edit_profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response.url)

    def test_edit_profile_flow(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("users:edit_profile"))
        self.assertEqual(response.context["form"].initial["name"], "Иван")
        response = self.client.post(
            reverse("users:edit_profile"),
            {
                "name": "Пётр",
                "surname": "Сидоров",
                "about": "hi",
                "phone": "89990001122",
                "github_url": "https://github.com/petr",
            },
        )
        self.assertRedirects(response, reverse("users:detail", args=[self.user.pk]))
        self.user.refresh_from_db()
        self.assertEqual((self.user.name, self.user.phone), ("Пётр", "+79990001122"))

    def test_change_password(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "pass12345",
                "new_password1": "NewPass98765",
                "new_password2": "NewPass98765",
            },
        )
        self.assertRedirects(response, reverse("users:detail", args=[self.user.pk]))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass98765"))
        self.assertEqual(self.client.get(reverse("users:change_password")).status_code, 200)

    def test_change_password_wrong_old(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "nope",
                "new_password1": "NewPass98765",
                "new_password2": "NewPass98765",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)

    def test_change_password_requires_login(self):
        self.assertEqual(self.client.get(reverse("users:change_password")).status_code, 302)


class UserListTests(TempMediaMixin, TestCase):
    def test_pagination_and_order(self):
        users = [make_user(email=f"u{i}@example.com") for i in range(13)]
        response = self.client.get(reverse("users:list"))
        page = response.context["participants"]
        self.assertEqual(len(page), 12)
        self.assertEqual(page[0], users[-1])  # новые сверху
        response = self.client.get(reverse("users:list") + "?page=2")
        self.assertEqual(len(response.context["participants"]), 1)

    def setup_graph(self):
        me = make_user(email="me@example.com")
        a = make_user(email="a@example.com")  # автор проекта, который я добавил в избранное
        b = make_user(email="b@example.com")  # автор проекта, где я участвую
        c = make_user(email="c@example.com")  # участвует в моём проекте и лайкнул мой проект
        d = make_user(email="d@example.com")  # посторонний
        pa = Project.objects.create(name="A", owner=a)
        pb = Project.objects.create(name="B", owner=b)
        pm = Project.objects.create(name="M", owner=me)
        pa.participants.add(a)
        pb.participants.add(b, me)
        pm.participants.add(me, c)
        me.favorites.add(pa)
        c.favorites.add(pm)
        return me, a, b, c, d

    def filtered(self, name):
        response = self.client.get(reverse("users:list"), {"filter": name})
        self.assertEqual(response.context["active_filter"], name)
        return set(response.context["participants"])

    def test_filters(self):
        me, a, b, c, d = self.setup_graph()
        self.client.force_login(me)
        self.assertEqual(self.filtered("owners-of-favorite-projects"), {a})
        self.assertEqual(self.filtered("owners-of-participating-projects"), {b})
        self.assertEqual(self.filtered("interested-in-my-projects"), {c})
        self.assertEqual(self.filtered("participants-of-my-projects"), {c})

    def test_filter_ignored_for_guest_and_unknown(self):
        me, *_ = self.setup_graph()
        response = self.client.get(reverse("users:list"), {"filter": "participants-of-my-projects"})
        self.assertIsNone(response.context["active_filter"])
        self.assertEqual(response.context["page_obj"].paginator.count, 5)
        self.client.force_login(me)
        response = self.client.get(reverse("users:list"), {"filter": "bogus"})
        self.assertIsNone(response.context["active_filter"])
        self.assertEqual(response.context["page_obj"].paginator.count, 5)

    def test_filter_kept_in_pagination_links(self):
        me, *_ = self.setup_graph()
        self.client.force_login(me)
        for i in range(13):
            u = make_user(email=f"x{i}@example.com")
            Project.objects.get(name="M").participants.add(u)
        response = self.client.get(reverse("users:list"), {"filter": "participants-of-my-projects"})
        self.assertContains(response, "filter=participants-of-my-projects&amp;page=2")
