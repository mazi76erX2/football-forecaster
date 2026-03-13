from celery import shared_task
from apps.matches.models import Match
from apps.predictions.models import MatchPrediction
from apps.predictions.llm.inference import LLMPredictionEnsemble


@shared_task
def generate_prediction_for_match(match_id: int):
    """
    Task to run ML & LLM models and generate predictions for a given match.
    """
    try:
        match = Match.objects.select_related("home_team", "away_team").get(id=match_id)
    except Match.DoesNotExist:
        return "Match not found"

    # 1. Run LLM Inference (Requires scraping news in a real flow)
    ensemble = LLMPredictionEnsemble()
    recent_news = [
        f"{match.home_team.name} has a strong form.",
        f"{match.away_team.name} missing key players.",
    ]  # Mocked

    # In a real sync task, you could use async_to_sync if making async LLM calls
    llm_output = ensemble.analyze_match_context(
        match.home_team.name, match.away_team.name, recent_news
    )

    # Parse LLM JSON output...
    import json

    try:
        if isinstance(llm_output, str):
            llm_data = json.loads(llm_output)
        else:
            llm_data = llm_output
    except Exception:
        llm_data = {
            "win_prob_a": 0.5,
            "win_prob_b": 0.3,
            "draw_prob": 0.2,
            "insights": "Parse failed",
        }

    # 2. Run PyTorch NN inference (mocking features currently)
    import pandas as pd
    from apps.predictions.nn.models import run_stats_inference
    import numpy as np

    dummy_features = pd.DataFrame(np.random.rand(1, 10))
    nn_preds = run_stats_inference(dummy_features, "dummy_path.pth")

    # Upsert Prediction
    prediction, _ = MatchPrediction.objects.update_or_create(
        match=match,
        defaults={
            "home_win_prob_nn": float(nn_preds[0][0]),
            "draw_prob_nn": float(nn_preds[0][1]),
            "away_win_prob_nn": float(nn_preds[0][2]),
            "home_win_prob_llm": llm_data.get("win_prob_a", 0.5),
            "draw_prob_llm": llm_data.get("draw_prob", 0.2),
            "away_win_prob_llm": llm_data.get("win_prob_b", 0.3),
            "llm_insights": llm_data.get("insights", ""),
            # Simple ensemble averaging
            "final_home_win_prob": (
                float(nn_preds[0][0]) + llm_data.get("win_prob_a", 0.5)
            )
            / 2,
            "final_draw_prob": (float(nn_preds[0][1]) + llm_data.get("draw_prob", 0.2))
            / 2,
            "final_away_win_prob": (
                float(nn_preds[0][2]) + llm_data.get("win_prob_b", 0.3)
            )
            / 2,
        },
    )
    return f"Prediction generated for match {match_id}"
