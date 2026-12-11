#!/bin/sh
set -e

echo "Применяем миграции..."
python manage.py migrate --noinput

echo "Собираем статику..."
python manage.py collectstatic --noinput

if [ "$LOAD_DEMO_DATA" = "True" ]; then
    echo "Загружаем демонстрационные данные..."
    python manage.py seed_demo
fi

exec "$@"
