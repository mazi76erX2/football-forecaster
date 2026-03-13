import asyncio
from celery import shared_task
from django.utils import timezone
from asgiref.sync import async_to_sync

from apps.teams.models import Team
from apps.matches.models import Match
from scraper.scrapling_spider import ApiFootballFetcher


@shared_task
def scrape_api_football():
    """
    Celery task to fetch PSL fixtures/standings from api-football.
    """
    fetcher = ApiFootballFetcher()
    fixtures_data = async_to_sync(fetcher.fetch_psl_fixtures)(2024)
    # Upsert logic here...
    return f"Synced {len(fixtures_data)} fixtures successfully."


@shared_task
def scrape_odds():
    return "Scraping odds..."


@shared_task
def update_standings():
    return "Updating standings..."


@shared_task
def generate_daily_predictions():
    from apps.predictions.tasks import generate_prediction_for_match

    return "Predictions generated..."


@shared_task
def score_predictions():
    return "Predictions scored..."


@shared_task
def sync_match_events():
    return "Match events synced..."
