"""Celery application configuration."""

from __future__ import annotations

import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

app = Celery("psl_predictions")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "scrape-api-football-daily": {
        "task": "scraper.tasks.scrape_api_football",
        "schedule": crontab(hour=4, minute=0),
    },
    "scrape-odds-morning": {
        "task": "scraper.tasks.scrape_odds",
        "schedule": crontab(hour=8, minute=0),
    },
    "update-standings-hourly": {
        "task": "scraper.tasks.update_standings",
        "schedule": crontab(minute=0),
    },
    "generate-predictions-daily": {
        "task": "scraper.tasks.generate_daily_predictions",
        "schedule": crontab(hour=5, minute=0),
    },
    "score-predictions-hourly": {
        "task": "scraper.tasks.score_predictions",
        "schedule": crontab(minute=15),
    },
    "sync-match-events": {
        "task": "scraper.tasks.sync_match_events",
        "schedule": crontab(minute=30),
    },
}
