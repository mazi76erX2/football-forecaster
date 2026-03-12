"""Development settings."""

from __future__ import annotations

from .base import *  # noqa: F401, F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
CORS_ALLOW_ALL_ORIGINS = True

DATABASES["default"]["OPTIONS"]["sslmode"] = "prefer"  # type: ignore[index]

CELERY_BROKER_URL = "redis://localhost:6379/0"

DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"
