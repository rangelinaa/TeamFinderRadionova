from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    status = forms.ChoiceField(
        label="Статус",
        choices=[
            (Project.Status.OPEN, "Открыт"),
            (Project.Status.CLOSED, "Закрыт"),
        ],
        initial=Project.Status.OPEN,
    )

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        labels = {
            "name": "Название проекта",
            "description": "Описание проекта",
            "github_url": "Ссылка на GitHub",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            "github_url": forms.URLInput(attrs={"placeholder": "https://github.com/username/repo"}),
        }
