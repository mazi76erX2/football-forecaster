"""Root URL configuration."""

from __future__ import annotations

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/teams/", include("apps.teams.urls")),
    path("api/v1/matches/", include("apps.matches.urls")),
    path("api/v1/predictions/", include("apps.predictions.urls")),
    path("api/v1/players/", include("apps.players.urls")),
]
