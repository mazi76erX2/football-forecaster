from django.db import models
from apps.teams.models import Team


class Player(models.Model):
    api_football_id = models.IntegerField(unique=True, null=True, blank=True)
    name = models.CharField(max_length=255)
    team = models.ForeignKey(
        Team, related_name="players", on_delete=models.SET_NULL, null=True
    )

    position = models.CharField(max_length=50, blank=True, null=True)
    number = models.IntegerField(null=True, blank=True)
    nationality = models.CharField(max_length=100, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "players"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
