"""
Feature engineering for the ML prediction model.

Builds a structured feature vector for each match from Django ORM data.
This is a simplified, schema-aware adaptation of the earlier design.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.db.models import Avg, Q

from apps.matches.models import Match
from apps.predictions.models import OddsConsensus
from apps.teams.models import Team


@dataclass(slots=True)
class MatchFeatures:
    """
    Feature vector for a single match — fed into ML model.
    """

    # Identity
    match_id: int = 0
    home_team_id: int = 0
    away_team_id: int = 0

    # Odds-derived features
    odds_home_prob: float = 1 / 3
    odds_draw_prob: float = 1 / 3
    odds_away_prob: float = 1 / 3
    odds_overround: float = 0.0
    odds_over_2_5_prob: float = 0.5
    odds_btts_prob: float = 0.5
    has_odds: bool = False

    # Form features (simple)
    home_recent_goals_for: float = 0.0
    home_recent_goals_against: float = 0.0
    away_recent_goals_for: float = 0.0
    away_recent_goals_against: float = 0.0

    # Context
    is_derby: bool = False
    days_since_home_last_match: int = 7
    days_since_away_last_match: int = 7

    def to_dict(self) -> dict[str, Any]:
        """
        Convert to flat dictionary for model input.
        """
        import dataclasses

        result: dict[str, Any] = {}
        for k, v in dataclasses.asdict(self).items():
            if k in {"match_id", "home_team_id", "away_team_id"}:
                continue
            if isinstance(v, bool):
                result[k] = 1.0 if v else 0.0
            else:
                result[k] = v
        return result

    def to_list(self) -> list[float]:
        """
        Convert to ordered float list for model input.
        """
        return [float(v) for v in self.to_dict().values()]

    @classmethod
    def feature_names(cls) -> list[str]:
        """
        Return ordered feature names matching to_list() output.
        """
        import dataclasses

        return [
            f.name
            for f in dataclasses.fields(cls)
            if f.name not in {"match_id", "home_team_id", "away_team_id"}
        ]


DERBIES: set[frozenset[str]] = {
    frozenset({"Kaizer Chiefs", "Orlando Pirates"}),
    frozenset({"Kaizer Chiefs", "Mamelodi Sundowns"}),
    frozenset({"Orlando Pirates", "Mamelodi Sundowns"}),
    frozenset({"SuperSport United", "Mamelodi Sundowns"}),
}


async def _recent_goal_stats(team: Team, before: datetime, limit: int = 5) -> dict[str, float]:
    """
    Compute simple recent goals for/against for a team's last N matches.
    """
    qs = Match.objects.filter(
        Q(home_team=team) | Q(away_team=team),
        date__lt=before,
        home_score__isnull=False,
        away_score__isnull=False,
    ).order_by("-date")[:limit]

    goals_for = 0.0
    goals_against = 0.0
    count = 0

    async for m in qs:
        count += 1
        is_home = m.home_team_id == team.id
        scored = m.home_score if is_home else m.away_score
        conceded = m.away_score if is_home else m.home_score
        goals_for += scored or 0
        goals_against += conceded or 0

    if count == 0:
        return {"gf": 0.0, "ga": 0.0}
    return {"gf": goals_for / count, "ga": goals_against / count}


async def build_features(match: Match) -> MatchFeatures:
    """
    Build a complete feature vector for a match prediction.
    """
    features = MatchFeatures(
        match_id=match.id,
        home_team_id=match.home_team_id,
        away_team_id=match.away_team_id,
    )

    home_team = match.home_team
    away_team = match.away_team

    # Odds
    try:
        consensus = await OddsConsensus.objects.aget(match=match)
    except OddsConsensus.DoesNotExist:
        consensus = None

    if consensus is not None:
        features.odds_home_prob = consensus.home_prob
        features.odds_draw_prob = consensus.draw_prob
        features.odds_away_prob = consensus.away_prob
        features.odds_overround = consensus.overround
        features.odds_over_2_5_prob = consensus.over_2_5_prob or 0.5
        features.odds_btts_prob = consensus.btts_prob or 0.5
        features.has_odds = True

    # Recent form
    home_form = await _recent_goal_stats(home_team, match.date)
    away_form = await _recent_goal_stats(away_team, match.date)

    features.home_recent_goals_for = home_form["gf"]
    features.home_recent_goals_against = home_form["ga"]
    features.away_recent_goals_for = away_form["gf"]
    features.away_recent_goals_against = away_form["ga"]

    # Simple contextual signals
    features.is_derby = frozenset({home_team.name, away_team.name}) in DERBIES

    last_home = (
        await Match.objects.filter(
            Q(home_team=home_team) | Q(away_team=home_team),
            date__lt=match.date,
        )
        .order_by("-date")
        .values("date")
        .afirst()
    )
    if last_home:
        features.days_since_home_last_match = (match.date - last_home["date"]).days

    last_away = (
        await Match.objects.filter(
            Q(home_team=away_team) | Q(away_team=away_team),
            date__lt=match.date,
        )
        .order_by("-date")
        .values("date")
        .afirst()
    )
    if last_away:
        features.days_since_away_last_match = (match.date - last_away["date"]).days

    return features

