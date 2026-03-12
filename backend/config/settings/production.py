"""Production settings — Azure free tier."""

from __future__ import annotations

from .base import *  # noqa: F401, F403

DEBUG = False

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31_536_000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

import os

ALLOWED_HOSTS = [
    os.environ.get("WEBSITE_HOSTNAME", ""),
    ".azurecontainerapps.io",
    ".vercel.app",
]

# Use Azure Blob Storage in production
if AZURE_STORAGE_ACCOUNT_NAME:
    STORAGES = {
        "default": {
            "BACKEND": "core.storage.AzureBlobStorage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage",
        },
    }
