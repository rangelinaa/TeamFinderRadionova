from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project
from users.models import User

DEMO_PASSWORD = "password123"

DEMO_USERS = [
    ("anna@example.com", "Анна", "Иванова", "Frontend-разработчица, люблю аккуратные интерфейсы."),
    ("boris@example.com", "Борис", "Петров", "Бэкенд на Django и PostgreSQL."),
    ("vera@example.com", "Вера", "Сидорова", "UX/UI дизайнер, рисую в Figma."),
    ("gleb@example.com", "Глеб", "Кузнецов", "Мобильная разработка, Kotlin."),
    ("daria@example.com", "Дарья", "Смирнова", "Аналитик данных, Python и SQL."),
    ("egor@example.com", "Егор", "Попов", "DevOps: Docker, CI/CD."),
    ("zoya@example.com", "Зоя", "Лебедева", "Тестировщица, автотесты на pytest."),
    ("igor@example.com", "Игорь", "Новиков", "Fullstack, пет-проекты по выходным."),
    ("kira@example.com", "Кира", "Морозова", "Продакт-менеджер, ищу команду."),
    ("lev@example.com", "Лев", "Волков", "Разработка игр на Godot."),
    ("maria@example.com", "Мария", "Орлова", "Технический писатель и редактор."),
    ("nikita@example.com", "Никита", "Зайцев", "ML-инженер, компьютерное зрение."),
    ("olga@example.com", "Ольга", "Соколова", "Верстальщица, HTML/CSS/JS."),
    ("pavel@example.com", "Павел", "Белов", "Go-разработчик, микросервисы."),
]

PROJECT_IDEAS = [
    ("TeamFinder", "Платформа для поиска команды под pet-проекты."),
    ("Трекер привычек", "Мобильное приложение для отслеживания полезных привычек."),
    ("Рецепты рядом", "Сервис рецептов из продуктов, которые есть дома."),
    ("Telegram-бот расписания", "Бот присылает расписание занятий и напоминает о дедлайнах."),
    ("Учёт расходов", "Веб-приложение для учёта личных финансов с графиками."),
    ("Игра «Сапёр» на Godot", "Классический сапёр с редактором уровней."),
    ("Каталог open-source", "Подборка интересных open-source проектов для новичков."),
    ("Карта велодорожек", "Интерактивная карта велодорожек города."),
    ("Платформа для менторов", "Помогаем джунам находить менторов."),
    ("Генератор резюме", "Конструктор резюме с экспортом в PDF."),
    ("Распознавание рукописного текста", "Нейросеть для распознавания конспектов."),
    ("Библиотека комиксов", "Читалка веб-комиксов с закладками."),
    ("Бронирование коворкингов", "Онлайн-бронирование рабочих мест."),
    ("Музыкальный плейлист друзей", "Совместные плейлисты и голосование за треки."),
    ("Погодный виджет", "Мини-приложение с прогнозом погоды на неделю."),
    ("Сервис обмена книгами", "Обмен бумажными книгами между читателями."),
    ("Квиз-платформа", "Создание и прохождение викторин онлайн."),
    ("Приложение для языка", "Карточки для изучения английских слов."),
]


class Command(BaseCommand):
    help = (
        "Создаёт демонстрационные данные: пользователей (пароль для всех — "
        f"{DEMO_PASSWORD}), их проекты, участие и избранное. Команду можно запускать повторно."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        users = []
        for index, (email, name, surname, about) in enumerate(DEMO_USERS):
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(
                    email=email,
                    password=DEMO_PASSWORD,
                    name=name,
                    surname=surname,
                    about=about,
                    phone=f"+7900000{index:04d}",
                    github_url=f"https://github.com/{email.split('@')[0]}",
                )
            users.append(user)

        created = 0
        for index, (title, description) in enumerate(PROJECT_IDEAS):
            owner = users[index % len(users)]
            project, was_created = Project.objects.get_or_create(
                name=title,
                owner=owner,
                defaults={
                    "description": description,
                    "github_url": f"https://github.com/{owner.email.split('@')[0]}/project-{index}",
                    "status": Project.Status.CLOSED if index % 7 == 6 else Project.Status.OPEN,
                },
            )
            project.participants.add(owner)
            if was_created:
                created += 1
                for offset in (1, 2):
                    project.participants.add(users[(index + offset) % len(users)])
                users[(index + 3) % len(users)].favorites.add(project)
                users[(index + 5) % len(users)].favorites.add(project)

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово: пользователей — {len(users)}, новых проектов — {created}. "
                f"Пароль для входа: {DEMO_PASSWORD} (например, anna@example.com)."
            )
        )
