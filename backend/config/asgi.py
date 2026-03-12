"""
ASGI entrypoint — Granian serves this.
https://docs.djangoproject.com/en/dev/howto/deployment/asgi/granian/

Run Command on Azure:
granian --interface asgi config.asgi:application --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

application = get_asgi_application()

