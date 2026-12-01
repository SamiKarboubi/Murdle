#!/bin/bash
set -e

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Running migrations..."
python manage.py migrate --noinput

if [ "${SEED_DEMO:-false}" = "true" ]; then
    echo "Loading the demo case..."
    python manage.py seed_demo
fi

if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    echo "Ensuring admin account '${DJANGO_SUPERUSER_USERNAME}' exists..."
    python manage.py createsuperuser --noinput \
        --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" 2>/dev/null \
        || echo "  (already exists)"
fi

echo "Starting server on port ${PORT:-8000}..."
exec daphne backend.asgi:application --bind 0.0.0.0 --port "${PORT:-8000}"
