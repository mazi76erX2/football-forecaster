"""Base Django settings for PSL Predictions."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import environ

env = environ.Env()

BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent

# ── CORE ────────────────────────────────────────────────────
SECRET_KEY: str = env("DJANGO_SECRET_KEY", default="dev-secret-key-change-in-production")
DEBUG: bool = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS: list[str] = env.list("DJANGO_ALLOWED_HOSTS", default=["*"])

# ── APPS ────────────────────────────────────────────────────
INSTALLED_APPS: list[str] = [
    "bolt",
    "bolt.auth",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "django_celery_beat",
    "django_celery_results",
    "apps.accounts",
    "apps.teams",
    "apps.matches",
    "apps.players",
    "apps.predictions",
]

MIDDLEWARE: list[str] = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "core.middleware.JWTAuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF: str = "config.urls"

TEMPLATES: list[dict[str, Any]] = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

ASGI_APPLICATION: str = "config.asgi.application"

# ── DATABASE ────────────────────────────────────────────────
DATABASES: dict[str, Any] = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("PGDATABASE", default="psl_predictions"),
        "USER": env("PGUSER", default="psl_admin"),
        "PASSWORD": env("PGPASSWORD", default=""),
        "HOST": env("PGHOST", default="localhost"),
        "PORT": env.int("PGPORT", default=5432),
        "OPTIONS": {
            "sslmode": env("PGSSLMODE", default="prefer"),
        },
    }
}

# ── AUTH ────────────────────────────────────────────────────
AUTH_USER_MODEL: str = "accounts.User"

GOOGLE_CLIENT_ID: str = env("GOOGLE_CLIENT_ID", default="")
GOOGLE_CLIENT_SECRET: str = env("GOOGLE_CLIENT_SECRET", default="")
GOOGLE_REDIRECT_URI: str = env("GOOGLE_REDIRECT_URI", default="")

JWT_SECRET: str = env("JWT_SECRET", default=SECRET_KEY)
JWT_ALGORITHM: str = "HS256"
JWT_EXPIRATION_HOURS: int = 24

# ── AZURE STORAGE ───────────────────────────────────────────
AZURE_STORAGE_ACCOUNT_NAME: str = env("AZURE_STORAGE_ACCOUNT_NAME", default="")
AZURE_STORAGE_ACCOUNT_KEY: str = env("AZURE_STORAGE_ACCOUNT_KEY", default="")
AZURE_STORAGE_CONTAINER: str = env("AZURE_STORAGE_CONTAINER", default="psl-media")
AZURE_CDN_ENDPOINT: str = env("AZURE_CDN_ENDPOINT", default="")

# ── CELERY ──────────────────────────────────────────────────
CELERY_BROKER_URL: str = env("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND: str = "django-db"
CELERY_BEAT_SCHEDULER: str = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_ACCEPT_CONTENT: list[str] = ["json"]
CELERY_TASK_SERIALIZER: str = "json"
CELERY_TIMEZONE: str = "Africa/Johannesburg"

# Service Bus connection string (Azure free tier)
_servicebus_conn = env("AZURE_SERVICEBUS_CONNECTION_STRING", default="")
if _servicebus_conn:
    CELERY_BROKER_URL = "azureservicebus://"
    CELERY_BROKER_TRANSPORT_OPTIONS: dict[str, Any] = {
        "connection_string": _servicebus_conn,
        "queue_name_prefix": "celery-",
    }

# ── CORS ────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS: list[str] = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:3000"],
)

# ── API-FOOTBALL ────────────────────────────────────────────
RAPIDAPI_KEY: str = env("RAPIDAPI_KEY", default="")
APIFOOTBALL_HOST: str = "api-football-v1.p.rapidapi.com"
PSL_LEAGUE_ID: int = 288

# ── LLM ─────────────────────────────────────────────────────
LLM_PROVIDER: str = env("LLM_PROVIDER", default="ollama")
LLM_BASE_URL: str = env("LLM_BASE_URL", default="http://localhost:11434")
LLM_MODEL: str = env("LLM_MODEL", default="qwen2.5:7b")
LLM_API_KEY: str = env("LLM_API_KEY", default="ollama")

AZURE_OPENAI_ENDPOINT: str = env("AZURE_OPENAI_ENDPOINT", default="")
AZURE_OPENAI_KEY: str = env("AZURE_OPENAI_KEY", default="")
AZURE_OPENAI_DEPLOYMENT: str = env("AZURE_OPENAI_DEPLOYMENT", default="")

OPENAI_API_KEY: str = env("OPENAI_API_KEY", default="")

# ── LOW MEMORY MODE ─────────────────────────────────────────
LOW_MEMORY_MODE: bool = env.bool("LOW_MEMORY_MODE", default=False)

PREDICTION_ENABLED_SIGNALS: list[str] = (
    ["poisson", "llm_direct"]
    if LOW_MEMORY_MODE
    else ["odds", "xgboost", "deep_nn", "temporal", "llm_direct", "poisson"]
)

# ── STATIC / DEFAULT PK ────────────────────────────────────
STATIC_URL: str = "/static/"
STATIC_ROOT: Path = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD: str = "django.db.models.BigAutoField"

# PyTorch threading
import torch

TORCH_NUM_THREADS: int = env.int("TORCH_NUM_THREADS", default=2)
torch.set_num_threads(TORCH_NUM_THREADS)
