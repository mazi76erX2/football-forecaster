#!/bin/bash
set -e

echo "=== PSL Predictions API Startup ==="

cd "$(dirname "$0")"

echo "Running migrations..."
uv run python manage.py migrate --noinput || echo "Warning: migrate failed (dev setup?)"

echo "Collecting static files..."
uv run python manage.py collectstatic --noinput || echo "Warning: collectstatic failed"

echo "Downloading model artifacts (if configured)..."
uv run python manage.py download_models || echo "Warning: model download failed (optional)"

echo "Starting ASGI server..."
exec uv run uvicorn config.asgi:application \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --workers "${WEB_WORKERS:-2}" \
    --log-level info

