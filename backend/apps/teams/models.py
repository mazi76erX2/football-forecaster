from django.db import models

class Team(models.Model):
    name = models.CharField(max_length=255, unique=True)
    api_football_id = models.IntegerField(unique=True, null=True, blank=True)
    logo_url = models.URLField(blank=True, null=True)
    founded = models.IntegerField(null=True, blank=True)
    stadium_name = models.CharField(max_length=255, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "teams"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
