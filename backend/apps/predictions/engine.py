"""
Ensemble prediction engine combining odds, ML, Poisson, and LLM signals.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from django.db.models import Avg

from apps.matches.models import Match
from apps.predictions.features import MatchFeatures, build_features
from apps.predictions.llm import generate_reasoning
from apps.predictions.ml_model import get_predictor
from apps.predictions.models import GeneratedPrediction, OddsConsensus


@dataclass(frozen=True, slots=True)
class PredictionResult:
    home_win_prob: float
    draw_prob: float
    away_win_prob: float
    predicted_outcome: str
    predicted_home_score: int
    predicted_away_score: int
    odds_home_prob: float
    odds_draw_prob: float
    odds_away_prob: float
    ml_home_prob: float
    ml_draw_prob: float
    ml_away_prob: float
    poisson_home_prob: float
    poisson_draw_prob: float
    poisson_away_prob: float
    value_bet_outcome: str
    value_bet_edge: float
    ensemble_confidence: float
    reasoning: str
    reasoning_model: str
    model_version: str


WEIGHTS_WITH_ODDS: dict[str, float] = {
    "odds": 0.4,
    "ml": 0.4,
    "poisson": 0.2,
}

WEIGHTS_WITHOUT_ODDS: dict[str, float] = {
    "odds": 0.0,
    "ml": 0.7,
    "poisson": 0.3,
}


def _poisson_pmf(lam: float, k: int) -> float:
    return (lam**k * math.exp(-lam)) / math.factorial(k)


def _poisson_score_matrix(
    home_lambda: float,
    away_lambda: float,
    max_goals: int = 6,
) -> tuple[float, float, float]:
    home_win = draw = away_win = 0.0
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            p = _poisson_pmf(home_lambda, i) * _poisson_pmf(away_lambda, j)
            if i > j:
                home_win += p
            elif i == j:
                draw += p
            else:
                away_win += p
    total = home_win + draw + away_win
    return home_win / total, draw / total, away_win / total


async def _poisson_predict(features: MatchFeatures, match: Match) -> dict[str, float]:
    league_avg = await Match.objects.filter(
        home_score__isnull=False,
        away_score__isnull=False,
    ).aaggregate(
        avg_home=Avg("home_score"),
        avg_away=Avg("away_score"),
    )
    lg_home = league_avg.get("avg_home") or 1.3
    lg_away = league_avg.get("avg_away") or 1.0

    home_lambda = features.home_recent_goals_for or lg_home
    away_lambda = features.away_recent_goals_for or lg_away

    home_lambda *= 1.08

    home_lambda = max(0.4, min(home_lambda, 3.5))
    away_lambda = max(0.3, min(away_lambda, 3.0))

    hp, dp, ap = _poisson_score_matrix(home_lambda, away_lambda)
    return {
        "home_prob": round(hp, 4),
        "draw_prob": round(dp, 4),
        "away_prob": round(ap, 4),
    }


def _softmax_three(h: float, d: float, a: float) -> tuple[float, float, float]:
    exps = [math.exp(h), math.exp(d), math.exp(a)]
    s = sum(exps)
    return exps[0] / s, exps[1] / s, exps[2] / s


def _detect_value_bet(
    ensemble: dict[str, float],
    odds: dict[str, float],
) -> tuple[str, float]:
    best_outcome = ""
    best_edge = 0.0

    for key, field in {
        "home_win": ("home_prob", "home_prob"),
        "draw": ("draw_prob", "draw_prob"),
        "away_win": ("away_prob", "away_prob"),
    }.items():
        ens_prob = ensemble[field[0]]
        odds_prob = odds.get(field[1], 0.0)
        if odds_prob <= 0:
            continue
        edge = ens_prob - odds_prob
        if edge > best_edge:
            best_edge = edge
            best_outcome = key

    return best_outcome, best_edge


async def generate_ensemble_prediction(match: Match) -> PredictionResult:
    """
    Full ensemble pipeline for a single match.
    """
    features = await build_features(match)

    try:
        consensus = await OddsConsensus.objects.aget(match=match)
        odds_probs = {
            "home_prob": consensus.home_prob,
            "draw_prob": consensus.draw_prob,
            "away_prob": consensus.away_prob,
        }
        has_odds = True
    except OddsConsensus.DoesNotExist:
        odds_probs = {
            "home_prob": 1 / 3,
            "draw_prob": 1 / 3,
            "away_prob": 1 / 3,
        }
        has_odds = False

    predictor = get_predictor()
    ml_probs = predictor.predict(features)
    poisson_probs = await _poisson_predict(features, match)

    w = WEIGHTS_WITH_ODDS if has_odds else WEIGHTS_WITHOUT_ODDS

    h = (
        w["odds"] * odds_probs["home_prob"]
        + w["ml"] * ml_probs["home_prob"]
        + w["poisson"] * poisson_probs["home_prob"]
    )
    d = (
        w["odds"] * odds_probs["draw_prob"]
        + w["ml"] * ml_probs["draw_prob"]
        + w["poisson"] * poisson_probs["draw_prob"]
    )
    a = (
        w["odds"] * odds_probs["away_prob"]
        + w["ml"] * ml_probs["away_prob"]
        + w["poisson"] * poisson_probs["away_prob"]
    )

    eh, ed, ea = _softmax_three(h, d, a)
    ensemble = {"home_prob": eh, "draw_prob": ed, "away_prob": ea}

    llm_data = await generate_reasoning(
        match,
        features,
        odds_probs,
        ml_probs,
        poisson_probs,
        ensemble,
    )
    adj = llm_data.get("adjustment", {}) or {}
    eh_adj = eh + float(adj.get("home_win_adj", 0.0))
    ed_adj = ed + float(adj.get("draw_adj", 0.0))
    ea_adj = ea + float(adj.get("away_win_adj", 0.0))
    eh_adj, ed_adj, ea_adj = _softmax_three(eh_adj, ed_adj, ea_adj)

    final = {"home_prob": eh_adj, "draw_prob": ed_adj, "away_prob": ea_adj}

    if eh_adj >= ed_adj and eh_adj >= ea_adj:
        outcome = "home_win"
    elif ea_adj >= eh_adj and ea_adj >= ed_adj:
        outcome = "away_win"
    else:
        outcome = "draw"

    value_outcome, value_edge = _detect_value_bet(final, odds_probs)

    result = PredictionResult(
        home_win_prob=final["home_prob"],
        draw_prob=final["draw_prob"],
        away_win_prob=final["away_prob"],
        predicted_outcome=outcome,
        predicted_home_score=1,
        predicted_away_score=0,
        odds_home_prob=odds_probs["home_prob"],
        odds_draw_prob=odds_probs["draw_prob"],
        odds_away_prob=odds_probs["away_prob"],
        ml_home_prob=ml_probs["home_prob"],
        ml_draw_prob=ml_probs["draw_prob"],
        ml_away_prob=ml_probs["away_prob"],
        poisson_home_prob=poisson_probs["home_prob"],
        poisson_draw_prob=poisson_probs["draw_prob"],
        poisson_away_prob=poisson_probs["away_prob"],
        value_bet_outcome=value_outcome,
        value_bet_edge=value_edge,
        ensemble_confidence=max(final.values()),
        reasoning=llm_data.get("analysis", ""),
        reasoning_model="llm-ensemble",
        model_version="v2-ensemble",
    )

    GeneratedPrediction.objects.update_or_create(
        match=match,
        defaults={
            "home_win_prob": result.home_win_prob,
            "draw_prob": result.draw_prob,
            "away_win_prob": result.away_win_prob,
            "predicted_outcome": result.predicted_outcome,
            "predicted_home_score": result.predicted_home_score,
            "predicted_away_score": result.predicted_away_score,
            "odds_home_prob": result.odds_home_prob,
            "odds_draw_prob": result.odds_draw_prob,
            "odds_away_prob": result.odds_away_prob,
            "ml_home_prob": result.ml_home_prob,
            "ml_draw_prob": result.ml_draw_prob,
            "ml_away_prob": result.ml_away_prob,
            "poisson_home_prob": result.poisson_home_prob,
            "poisson_draw_prob": result.poisson_draw_prob,
            "poisson_away_prob": result.poisson_away_prob,
            "value_bet_outcome": result.value_bet_outcome,
            "value_bet_edge": result.value_bet_edge,
            "ensemble_confidence": result.ensemble_confidence,
            "model_version": result.model_version,
            "reasoning": result.reasoning,
            "reasoning_model": result.reasoning_model,
        },
    )

    return result

