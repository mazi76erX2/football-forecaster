"""
Utilities for fetching and processing bookmaker odds for PSL matches.

This is adapted from the previous conversation design and kept focused on:
- API-Football odds retrieval
- Optional The Odds API support
- Consensus odds calculation and implied probabilities
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx
from django.conf import settings


APIFOOTBALL_BASE = "https://api-football-v1.p.rapidapi.com/v3"
ODDS_API_BASE = "https://api.the-odds-api.com/v4"


def _apifootball_headers() -> dict[str, str]:
    return {
        "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
        "X-RapidAPI-Host": getattr(settings, "APIFOOTBALL_HOST", "api-football-v1.p.rapidapi.com"),
    }


async def fetch_apifootball_odds(
    fixture_external_id: int | None = None,
    season: int | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch match odds from API-Football.

    API-Football provides pre-match odds from multiple bookmakers
    including Bet365, Unibet, 1xBet, etc.
    """
    params: dict[str, Any] = {
        "league": settings.PSL_LEAGUE_ID,
    }

    if fixture_external_id is not None:
        params["fixture"] = fixture_external_id
    if season is not None:
        params["season"] = season
    else:
        now = datetime.now(tz=UTC)
        params["season"] = now.year if now.month >= 8 else now.year - 1

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(
            f"{APIFOOTBALL_BASE}/odds",
            headers=_apifootball_headers(),
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    results: list[dict[str, Any]] = []
    for entry in data.get("response", []):
        fixture = entry.get("fixture", {})
        fixture_id = fixture.get("id")

        for bookmaker in entry.get("bookmakers", []):
            bookmaker_name = bookmaker.get("name", "")

            for bet in bookmaker.get("bets", []):
                bet_label = bet.get("name", "")

                # Match Winner (1X2)
                if bet_label == "Match Winner":
                    odds_map: dict[str, float] = {}
                    for value in bet.get("values", []):
                        odds_map[value["value"]] = float(value["odd"])

                    results.append(
                        {
                            "fixture_external_id": fixture_id,
                            "bookmaker": bookmaker_name,
                            "market": "1x2",
                            "home_odds": odds_map.get("Home", 0.0),
                            "draw_odds": odds_map.get("Draw", 0.0),
                            "away_odds": odds_map.get("Away", 0.0),
                        },
                    )

                # Over/Under 2.5
                elif bet_label in {"Goals Over/Under", "Over/Under 2.5"}:
                    ou_map: dict[str, float] = {}
                    for value in bet.get("values", []):
                        ou_map[value["value"]] = float(value["odd"])

                    results.append(
                        {
                            "fixture_external_id": fixture_id,
                            "bookmaker": bookmaker_name,
                            "market": "over_under_2.5",
                            "over_odds": ou_map.get("Over 2.5", 0.0),
                            "under_odds": ou_map.get("Under 2.5", 0.0),
                        },
                    )

                # Both Teams to Score
                elif bet_label == "Both Teams Score":
                    btts_map: dict[str, float] = {}
                    for value in bet.get("values", []):
                        btts_map[value["value"]] = float(value["odd"])

                    results.append(
                        {
                            "fixture_external_id": fixture_id,
                            "bookmaker": bookmaker_name,
                            "market": "btts",
                            "yes_odds": btts_map.get("Yes", 0.0),
                            "no_odds": btts_map.get("No", 0.0),
                        },
                    )

    return results


async def fetch_the_odds_api(event_id: str | None = None) -> list[dict[str, Any]]:
    """
    Fetch odds from The Odds API (alternative/supplementary source).

    Free tier: 500 requests/month. Covers SA Premier Division.
    """
    api_key = getattr(settings, "THE_ODDS_API_KEY", "")
    if not api_key:
        return []

    params: dict[str, Any] = {
        "apiKey": api_key,
        "regions": "eu,uk",
        "markets": "h2h,totals",
        "oddsFormat": "decimal",
    }

    # Hard-coded PSL key from The Odds API
    sport_key = "soccer_south_africa_premier_division"

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(
            f"{ODDS_API_BASE}/sports/{sport_key}/odds",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    results: list[dict[str, Any]] = []
    for event in data:
        for bookmaker in event.get("bookmakers", []):
            for market in bookmaker.get("markets", []):
                if market.get("key") != "h2h":
                    continue

                outcomes = {o["name"]: o["price"] for o in market.get("outcomes", [])}
                results.append(
                    {
                        "event_id": event.get("id"),
                        "home_team_name": event.get("home_team"),
                        "away_team_name": event.get("away_team"),
                        "commence_time": event.get("commence_time"),
                        "bookmaker": bookmaker.get("title"),
                        "market": "1x2",
                        "home_odds": outcomes.get(event.get("home_team"), 0.0),
                        "draw_odds": outcomes.get("Draw", 0.0),
                        "away_odds": outcomes.get(event.get("away_team"), 0.0),
                    },
                )

    return results


def decimal_odds_to_implied_prob(odds: float) -> float:
    """
    Convert decimal odds to implied probability.
    """
    if odds <= 0:
        return 0.0
    return 1.0 / odds


def remove_overround(
    home_prob: float,
    draw_prob: float,
    away_prob: float,
) -> tuple[float, float, float]:
    """
    Remove bookmaker margin (overround) to get fair probabilities.
    """
    total = home_prob + draw_prob + away_prob
    if total == 0:
        return 1 / 3, 1 / 3, 1 / 3
    return home_prob / total, draw_prob / total, away_prob / total


def consensus_odds(
    odds_entries: list[dict[str, Any]],
) -> dict[str, float]:
    """
    Calculate consensus (average) odds across all bookmakers.

    Returns fair probabilities with overround removed plus
    simple Over 2.5 and BTTS probabilities if available.
    """
    h2h_entries = [e for e in odds_entries if e.get("market") == "1x2"]

    if not h2h_entries:
        return {
            "home_prob": 1 / 3,
            "draw_prob": 1 / 3,
            "away_prob": 1 / 3,
            "avg_home_odds": 0.0,
            "avg_draw_odds": 0.0,
            "avg_away_odds": 0.0,
            "num_bookmakers": 0,
            "overround": 0.0,
            "over_2_5_prob": 0.5,
            "btts_prob": 0.5,
        }

    home_odds_list = [e["home_odds"] for e in h2h_entries if e.get("home_odds", 0) > 0]
    draw_odds_list = [e["draw_odds"] for e in h2h_entries if e.get("draw_odds", 0) > 0]
    away_odds_list = [e["away_odds"] for e in h2h_entries if e.get("away_odds", 0) > 0]

    avg_home = sum(home_odds_list) / len(home_odds_list) if home_odds_list else 3.0
    avg_draw = sum(draw_odds_list) / len(draw_odds_list) if draw_odds_list else 3.0
    avg_away = sum(away_odds_list) / len(away_odds_list) if away_odds_list else 3.0

    raw_home = decimal_odds_to_implied_prob(avg_home)
    raw_draw = decimal_odds_to_implied_prob(avg_draw)
    raw_away = decimal_odds_to_implied_prob(avg_away)

    overround = raw_home + raw_draw + raw_away - 1.0
    fair_home, fair_draw, fair_away = remove_overround(raw_home, raw_draw, raw_away)

    # Over/Under consensus
    ou_entries = [e for e in odds_entries if e.get("market") == "over_under_2.5"]
    over_prob = 0.5
    if ou_entries:
        over_odds = [e["over_odds"] for e in ou_entries if e.get("over_odds", 0) > 0]
        if over_odds:
            avg_over = sum(over_odds) / len(over_odds)
            over_prob = decimal_odds_to_implied_prob(avg_over)

    # BTTS consensus
    btts_entries = [e for e in odds_entries if e.get("market") == "btts"]
    btts_prob = 0.5
    if btts_entries:
        yes_odds = [e["yes_odds"] for e in btts_entries if e.get("yes_odds", 0) > 0]
        if yes_odds:
            avg_yes = sum(yes_odds) / len(yes_odds)
            btts_prob = decimal_odds_to_implied_prob(avg_yes)

    return {
        "home_prob": round(fair_home, 4),
        "draw_prob": round(fair_draw, 4),
        "away_prob": round(fair_away, 4),
        "avg_home_odds": round(avg_home, 2),
        "avg_draw_odds": round(avg_draw, 2),
        "avg_away_odds": round(avg_away, 2),
        "num_bookmakers": len(h2h_entries),
        "overround": round(overround, 4),
        "over_2_5_prob": round(over_prob, 4),
        "btts_prob": round(btts_prob, 4),
    }

