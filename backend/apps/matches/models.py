from django.db import models
from apps.teams.models import Team


class Match(models.Model):
    api_football_id = models.IntegerField(unique=True, null=True, blank=True)
    home_team = models.ForeignKey(
        Team, related_name="home_matches", on_delete=models.CASCADE
    )
    away_team = models.ForeignKey(
        Team, related_name="away_matches", on_delete=models.CASCADE
    )
    date = models.DateTimeField()
    venue = models.CharField(max_length=255, blank=True, null=True)

    # Status (e.g., Scheduled, Finished)
    status = models.CharField(max_length=50, default="Scheduled")

    # Results
    home_score = models.IntegerField(null=True, blank=True)
    away_score = models.IntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "matches"
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.home_team} vs {self.away_team} on {self.date.date()}"
