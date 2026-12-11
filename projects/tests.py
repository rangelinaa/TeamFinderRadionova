from django.test import TestCase
from django.urls import reverse

from team_finder.test_utils import TempMediaMixin
from users.models import User

from .forms import ProjectForm
from .models import Project


def make_user(email="owner@example.com", **kw):
    return User.objects.create_user(
        email=email, password="pass12345", name="Иван", surname="Петров", **kw
    )


class ProjectBaseTest(TempMediaMixin, TestCase):
    def setUp(self):
        self.owner = make_user()
        self.other = make_user("other@example.com")
        self.project = Project.objects.create(name="Проект", description="d", owner=self.owner)
        self.project.participants.add(self.owner)


class ModelAndFormTests(ProjectBaseTest):
    def test_defaults_and_relations(self):
        self.assertEqual(self.project.status, "open")
        self.assertIn(self.project, self.owner.owned_projects.all())
        self.assertIn(self.project, self.owner.participated_projects.all())
        self.other.favorites.add(self.project)
        self.assertIn(self.other, self.project.interested_users.all())

    def test_form_validation(self):
        self.assertFalse(ProjectForm({"name": "", "status": "open"}).is_valid())
        self.assertFalse(ProjectForm({"name": "x" * 201, "status": "open"}).is_valid())
        self.assertFalse(ProjectForm({"name": "x", "status": "weird"}).is_valid())
        self.assertFalse(
            ProjectForm(
                {"name": "x", "status": "open", "github_url": "https://example.com/a"}
            ).is_valid()
        )
        self.assertTrue(
            ProjectForm(
                {"name": "x", "status": "closed", "github_url": "https://github.com/a/b"}
            ).is_valid()
        )

    def test_cascade_delete(self):
        self.owner.delete()
        self.assertFalse(Project.objects.filter(pk=self.project.pk).exists())


class ProjectListTests(ProjectBaseTest):
    def test_root_redirects(self):
        self.assertRedirects(
            self.client.get("/"), reverse("projects:list"), fetch_redirect_response=False
        )

    def test_pagination_and_order(self):
        for i in range(13):
            Project.objects.create(name=f"P{i}", owner=self.owner)
        response = self.client.get(reverse("projects:list"))
        projects = list(response.context["projects"])
        self.assertEqual(len(projects), 12)
        self.assertEqual(projects[0].name, "P12")
        response = self.client.get(reverse("projects:list"), {"page": 2})
        self.assertEqual(len(response.context["projects"]), 2)
        self.assertContains(response, "pagination")

    def test_create_button_only_for_authenticated(self):
        url = reverse("projects:list")
        self.assertNotContains(self.client.get(url), "+ Создать проект")
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), "+ Создать проект")

    def test_favorite_icon_only_for_authenticated(self):
        url = reverse("projects:list")
        self.assertNotContains(self.client.get(url), "data-project-id")
        self.client.force_login(self.other)
        self.assertContains(self.client.get(url), "data-project-id")

    def test_empty_list(self):
        Project.objects.all().delete()
        self.assertContains(self.client.get(reverse("projects:list")), "Пока нет проектов")


class ProjectCrudTests(ProjectBaseTest):
    def test_create_requires_login(self):
        response = self.client.get(reverse("projects:create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response.url)

    def test_create_project(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("projects:create"))
        self.assertFalse(response.context["is_edit"])
        response = self.client.post(
            reverse("projects:create"),
            {"name": "Новый", "description": "text", "github_url": "", "status": "open"},
        )
        project = Project.objects.get(name="Новый")
        self.assertRedirects(response, reverse("projects:detail", args=[project.pk]))
        self.assertEqual(project.owner, self.owner)
        self.assertIn(self.owner, project.participants.all())

    def test_create_invalid(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("projects:create"), {"name": "", "status": "open"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)

    def test_edit_only_owner(self):
        url = reverse("projects:edit", args=[self.project.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, {"name": "hack", "status": "open"}).status_code, 403)
        self.client.force_login(self.owner)
        response = self.client.get(url)
        self.assertTrue(response.context["is_edit"])
        self.assertEqual(response.context["form"].initial["name"], "Проект")
        response = self.client.post(
            url, {"name": "Обновлён", "description": "", "status": "closed"}
        )
        self.assertRedirects(response, reverse("projects:detail", args=[self.project.pk]))
        self.project.refresh_from_db()
        self.assertEqual((self.project.name, self.project.status), ("Обновлён", "closed"))

    def test_detail(self):
        response = self.client.get(reverse("projects:detail", args=[self.project.pk]))
        self.assertTemplateUsed(response, "projects/project-details.html")
        self.assertEqual(response.context["project"], self.project)
        self.assertContains(response, "<title>Проект</title>", html=True)
        self.assertEqual(self.client.get(reverse("projects:detail", args=[9999])).status_code, 404)

    def test_detail_buttons(self):
        url = reverse("projects:detail", args=[self.project.pk])
        self.client.force_login(self.owner)
        response = self.client.get(url)
        self.assertContains(response, "Завершить проект")
        self.assertNotContains(response, "participate-btn")
        self.client.force_login(self.other)
        response = self.client.get(url)
        self.assertContains(response, "Участвовать")
        self.assertNotContains(response, "Завершить проект")


class ProjectActionTests(ProjectBaseTest):
    def post(self, name, project=None):
        return self.client.post(reverse(f"projects:{name}", args=[(project or self.project).pk]))

    def test_complete(self):
        self.assertEqual(self.post("complete").status_code, 401)
        self.client.force_login(self.other)
        self.assertEqual(self.post("complete").status_code, 403)
        self.client.force_login(self.owner)
        response = self.post("complete")
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")
        self.assertEqual(self.post("complete").status_code, 400)

    def test_complete_get_not_allowed(self):
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.get(reverse("projects:complete", args=[self.project.pk])).status_code, 405
        )

    def test_toggle_participate(self):
        self.assertEqual(self.post("toggle_participate").status_code, 401)
        self.client.force_login(self.other)
        self.assertEqual(
            self.post("toggle_participate").json(), {"status": "ok", "participant": True}
        )
        self.assertIn(self.other, self.project.participants.all())
        self.assertEqual(
            self.post("toggle_participate").json(), {"status": "ok", "participant": False}
        )
        self.assertNotIn(self.other, self.project.participants.all())

    def test_owner_cannot_leave(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.post("toggle_participate").status_code, 403)
        self.assertIn(self.owner, self.project.participants.all())

    def test_cannot_join_closed_project(self):
        self.project.status = "closed"
        self.project.save()
        self.client.force_login(self.other)
        self.assertEqual(self.post("toggle_participate").status_code, 400)

    def test_paths_without_trailing_slash(self):
        self.client.force_login(self.other)
        response = self.client.post(f"/projects/{self.project.pk}/toggle-participate")
        self.assertEqual(response.json()["participant"], True)

    def test_toggle_favorite(self):
        self.assertEqual(self.post("toggle_favorite").status_code, 401)
        self.client.force_login(self.other)
        self.assertEqual(self.post("toggle_favorite").json(), {"status": "ok", "favorited": True})
        self.assertIn(self.project, self.other.favorites.all())
        self.assertEqual(self.post("toggle_favorite").json(), {"status": "ok", "favorited": False})
        self.assertNotIn(self.project, self.other.favorites.all())

    def test_favorites_page(self):
        url = reverse("projects:favorites")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(list(self.client.get(url).context["projects"]), [])
        self.other.favorites.add(self.project)
        response = self.client.get(url)
        self.assertEqual(list(response.context["projects"]), [self.project])
        self.assertTemplateUsed(response, "projects/favorite_projects.html")
        self.client.force_login(self.owner)
        self.assertEqual(list(self.client.get(url).context["projects"]), [])
