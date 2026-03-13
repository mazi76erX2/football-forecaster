"""
Scoring logic for user predictions.
"""

from __future__ import annotations

from apps.matches.models import Match
from apps.predictions.models import Prediction


def calculate_points(prediction: Prediction, match: Match) -> int:
    """
    Calculate points for a user's prediction against the actual match result.

    Simple scheme:
    - 3 points for correct outcome (home/draw/away)
    - +5 bonus points for exact scoreline
    """
    if match.home_score is None or match.away_score is None:
        return 0

    if match.home_score > match.away_score:
        actual_outcome = Prediction.Outcome.HOME_WIN
    elif match.home_score < match.away_score:
        actual_outcome = Prediction.Outcome.AWAY_WIN
    else:
        actual_outcome = Prediction.Outcome.DRAW

    points = 0
    if prediction.predicted_outcome == actual_outcome:
        points += 3

    if (
        prediction.predicted_home_score is not None
        and prediction.predicted_away_score is not None
        and prediction.predicted_home_score == match.home_score
        and prediction.predicted_away_score == match.away_score
    ):
        points += 5

    return points

