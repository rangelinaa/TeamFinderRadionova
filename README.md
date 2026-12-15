# TeamFinder

TeamFinder — платформа, где разработчики, дизайнеры и другие специалисты находят единомышленников
для совместной работы над pet-проектами. Пользователи публикуют идеи проектов, откликаются на чужие,
собирают команду и знакомятся друг с другом через публичные профили.

## Возможности

- Регистрация и вход по адресу электронной почты, смена пароля.
- Профиль пользователя: аватар (по умолчанию генерируется автоматически), «о себе», телефон, ссылка на GitHub.
- Создание, редактирование и завершение проектов; список проектов с пагинацией, новые сверху.
- Участие в чужих проектах: можно присоединиться и отказаться от участия.
- Избранное: добавление проектов в избранное и отдельная страница избранного.
- Список пользователей с пагинацией и фильтрами: авторы избранных проектов, авторы проектов, в которых я участвую,
  пользователи, которым нравятся мои проекты, участники моих проектов.
- Админ-панель: управление пользователями (создание, блокировка, удаление, смена пароля) и проектами.

## Стек

Python 3.13, Django 5.2, PostgreSQL 16, Pillow, Gunicorn, WhiteNoise, Docker и Docker Compose.

## Развёртывание

### 1. Подготовка

```bash
git clone <ссылка на репозиторий>
cd <папка репозитория>
copy .env_example .env
```

### 2. Заполнение `.env`

| Переменная | Описание | Пример |
|---|---|---|
| `DJANGO_SECRET_KEY` | секретный ключ Django | `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
| `DJANGO_DEBUG` | режим отладки: `True` для разработки, `False` для продакшена | `True` |
| `DJANGO_ALLOWED_HOSTS` | разрешённые хосты через запятую | `localhost,127.0.0.1,[::1]` |
| `POSTGRES_DB` | имя базы данных | `team_finder` |
| `POSTGRES_USER` | пользователь базы данных | `team_finder` |
| `POSTGRES_PASSWORD` | пароль пользователя базы данных | `team_finder` |
| `POSTGRES_HOST` | адрес базы данных | `localhost` |
| `POSTGRES_PORT` | порт базы данных (если 5432 занят, поставьте, например, `5433`) | `5432` |

### 3а. Локальный запуск

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d db
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Сайт: http://localhost:8000, админ-панель: http://localhost:8000/admin/
(суперпользователь создаётся командой `python manage.py createsuperuser`).

### 3б. Запуск в Docker

```bash
docker compose up --build
```

При старте автоматически применяются миграции, собирается статика и загружаются демо-данные. 
Данные хранятся в volumes `postgres_data` и `media_data`.

## Тесты и проверка стиля

```bash
pip install -r requirements-dev.txt
python manage.py test
flake8
```

## Автор

Радионова Ангелина Витальевна

- GitHub: https://github.com/rangelinaa
- Почта: angela200229@gmail.com