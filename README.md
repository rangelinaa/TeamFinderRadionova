# TeamFinder

Платформа для поиска единомышленников для pet-проектов (вариант 1: «Избранное» и фильтрация пользователей).
Стек: Python 3.13, Django 5.2, PostgreSQL 16, Pillow, Docker Compose.

## Запуск

### Локально

python -m venv venv
venv\Scripts\activate              
pip install -r requirements.txt
copy .env_example .env
docker compose up -d db
python manage.py migrate
python manage.py seed_demo
python manage.py runserver

Сайт: http://localhost:8000, админ-панель: http://localhost:8000/admin/ (суперпользователь: `python manage.py createsuperuser`).

### В Docker

cp .env_example .env
docker compose up --build

Миграции, сборка статики и загрузка демо-данных выполняются при старте. Данные хранятся в volumes `postgres_data` и `media_data`.

### Демо-данные

`python manage.py seed_demo` создаёт 14 пользователей (у каждого есть проект), участие в проектах и избранное. Пароль у всех `password123`, например `anna@example.com`.

### Тесты и стиль кода

pip install -r requirements-dev.txt
python manage.py test
flake8
