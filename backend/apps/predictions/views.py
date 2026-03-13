import asyncio
from django.http import JsonResponse
from asgiref.sync import sync_to_async

from apps.predictions.models import MatchPrediction
from apps.matches.models import Match


@sync_to_async
def get_prediction_data(match_id: int):
    try:
        prediction = MatchPrediction.objects.select_related(
            "match", "match__home_team", "match__away_team"
        ).get(match__id=match_id)
        return {
            "match_id": prediction.match.id,
            "home_team": prediction.match.home_team.name,
            "away_team": prediction.match.away_team.name,
            "date": prediction.match.date,
            "status": prediction.match.status,
            "predictions": {
                "neural_network": {
                    "home_win": prediction.home_win_prob_nn,
                    "draw": prediction.draw_prob_nn,
                    "away_win": prediction.away_win_prob_nn,
                },
                "llm": {
                    "home_win": prediction.home_win_prob_llm,
                    "draw": prediction.draw_prob_llm,
                    "away_win": prediction.away_win_prob_llm,
                    "insights": prediction.llm_insights,
                },
                "final": {
                    "home_win": prediction.final_home_win_prob,
                    "draw": prediction.final_draw_prob,
                    "away_win": prediction.final_away_win_prob,
                },
            },
        }
    except MatchPrediction.DoesNotExist:
        return None


async def match_prediction_detail(request, match_id: int):
    """
    Async view to fetch match prediction details.
    """
    if request.method == "GET":
        data = await get_prediction_data(match_id)
        if not data:
            return JsonResponse({"error": "Prediction not found."}, status=404)
        return JsonResponse(data)

    return JsonResponse({"error": "Method not allowed"}, status=405)
