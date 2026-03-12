"""Test settings."""

from __future__ import annotations

from .base import *  # noqa: F401, F403

DEBUG = True
DATABASES["default"] = {  # type: ignore[index]
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": ":memory:",
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
LOW_MEMORY_MODE = True
