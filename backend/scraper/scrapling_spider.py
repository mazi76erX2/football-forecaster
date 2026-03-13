"""
Data ingestion pipeline wrapping `scrapling` and rapidapi `api-football`.
Designed to be triggered by Celery or external GitHub Actions/Azure Functions.
"""

from typing import Any, Dict, List

import httpx
from scrapling.core import AdaptiveSpider


class ApiFootballFetcher:
    """
    Client for rapidapi's api-football.
    """

    def __init__(self, api_key: str, host: str = "api-football-v1.p.rapidapi.com"):
        self.api_key = api_key
        self.host = host
        self.base_url = f"https://{self.host}/v3"

    async def fetch_psl_fixtures(self, league_id: str, season: int) -> List[Dict]:
        """
        Fetch South African PSL fixtures.
        """
        headers = {"X-RapidAPI-Key": self.api_key, "X-RapidAPI-Host": self.host}
        params = {"league": league_id, "season": str(season)}

        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.base_url}/fixtures",
                headers=headers,
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", [])


class PSLNewsSpider(AdaptiveSpider):
    """
    Scrapling Spider for aggregating PSL news from various sources to feed
    into the NLTK / LLM context pipeline.
    """

    start_urls = ["https://www.goal.com/en-za/premier-soccer-league/"]

    def parse(self, response: Any):
        """Extract headline features."""
        # Note: Scrapling automatically handles bypasses and adaptive routing
        # Example pseudo-extraction:
        articles = response.css("article.news-item")
        for article in articles:
            yield {
                "title": article.css("h2.headline::text").get(),
                "link": response.urljoin(article.css("a::attr(href)").get()),
            }
