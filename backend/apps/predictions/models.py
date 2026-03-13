from django.db import models
from apps.matches.models import Match


class MatchPrediction(models.Model):
    match = models.OneToOneField(
        Match, related_name="prediction", on_delete=models.CASCADE
    )

    # Statistical NN Outputs
    home_win_prob_nn = models.FloatField(null=True, blank=True)
    draw_prob_nn = models.FloatField(null=True, blank=True)
    away_win_prob_nn = models.FloatField(null=True, blank=True)

    # LLM Sentiment Outputs
    home_win_prob_llm = models.FloatField(null=True, blank=True)
    draw_prob_llm = models.FloatField(null=True, blank=True)
    away_win_prob_llm = models.FloatField(null=True, blank=True)
    llm_insights = models.JSONField(default=dict, blank=True)

    # Ensemble / Final Prediction
    final_home_win_prob = models.FloatField(null=True, blank=True)
    final_draw_prob = models.FloatField(null=True, blank=True)
    final_away_win_prob = models.FloatField(null=True, blank=True)

    predicted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "match_predictions"

    def __str__(self) -> str:
        return f"Prediction: {self.match}"
