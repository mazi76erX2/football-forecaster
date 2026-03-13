"""
LLM-powered prediction reasoning.

Generates human-readable analysis narratives and optional probability
adjustments using Azure OpenAI or OpenAI.
"""

from __future__ import annotations

import json
from typing import Any

from django.conf import settings
from openai import AsyncAzureOpenAI, AsyncOpenAI

from apps.matches.models import Match
from apps.predictions.features import MatchFeatures


def _get_client() -> AsyncAzureOpenAI | AsyncOpenAI:
    if getattr(settings, "AZURE_OPENAI_ENDPOINT", ""):
        return AsyncAzureOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_KEY,
            api_version="2024-10-21",
        )
    return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


SYSTEM_PROMPT = """
You are an expert South African Premier Soccer League (PSL) analyst.
You provide detailed, data-driven match predictions and reasoning.

You will receive:
- Match details (teams, venue, date)
- Statistical model probabilities from multiple models
- Key features and form data
- Bookmaker odds consensus

Respond in JSON:
{
  "analysis": "text",
  "key_factors": ["..."],
  "upset_potential": "low|medium|high",
  "adjustment": {
    "home_win_adj": 0.0,
    "draw_adj": 0.0,
    "away_win_adj": 0.0,
    "reasoning": "..."
  },
  "predicted_scoreline": "1-0",
  "confidence": "low|medium|high"
}
""".strip()


def _build_user_prompt(
    match: Match,
    features: MatchFeatures,
    odds_probs: dict[str, float],
    ml_probs: dict[str, float],
    poisson_probs: dict[str, float],
    ensemble_probs: dict[str, float],
) -> str:
    return f"""
MATCH: {match.home_team.name} vs {match.away_team.name}
VENUE: {match.venue or "Unknown"} (Home: {match.home_team.name})
DATE: {match.date.isoformat()}

Bookmaker Consensus: H {odds_probs.get("home_prob", 0):.1%} | D {odds_probs.get("draw_prob", 0):.1%} | A {odds_probs.get("away_prob", 0):.1%}
ML Model:            H {ml_probs.get("home_prob", 0):.1%} | D {ml_probs.get("draw_prob", 0):.1%} | A {ml_probs.get("away_prob", 0):.1%}
Poisson Model:       H {poisson_probs.get("home_prob", 0):.1%} | D {poisson_probs.get("draw_prob", 0):.1%} | A {poisson_probs.get("away_prob", 0):.1%}
Current Ensemble:    H {ensemble_probs.get("home_prob", 0):.1%} | D {ensemble_probs.get("draw_prob", 0):.1%} | A {ensemble_probs.get("away_prob", 0):.1%}

Derby: {"YES" if features.is_derby else "No"}
Home recent GF/GA: {features.home_recent_goals_for:.1f}/{features.home_recent_goals_against:.1f}
Away recent GF/GA: {features.away_recent_goals_for:.1f}/{features.away_recent_goals_against:.1f}
Over 2.5 prob: {features.odds_over_2_5_prob:.0%}
BTTS prob: {features.odds_btts_prob:.0%}
""".strip()


async def generate_reasoning(
    match: Match,
    features: MatchFeatures,
    odds_probs: dict[str, float],
    ml_probs: dict[str, float],
    poisson_probs: dict[str, float],
    ensemble_probs: dict[str, float],
) -> dict[str, Any]:
    """
    Generate LLM analysis and optional probability adjustments.
    """
    client = _get_client()
    message = _build_user_prompt(
        match,
        features,
        odds_probs,
        ml_probs,
        poisson_probs,
        ensemble_probs,
    )

    model_name = getattr(settings, "AZURE_OPENAI_DEPLOYMENT", "") or "gpt-4o-mini"

    try:
        resp = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
            temperature=0.3,
            max_tokens=900,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or "{}"
        return json.loads(content)
    except Exception:
        return {
            "analysis": "Statistical analysis only — LLM reasoning unavailable.",
            "key_factors": [],
            "upset_potential": "medium",
            "adjustment": {
                "home_win_adj": 0.0,
                "draw_adj": 0.0,
                "away_win_adj": 0.0,
                "reasoning": "No adjustment.",
            },
            "predicted_scoreline": None,
            "confidence": "medium",
        }

