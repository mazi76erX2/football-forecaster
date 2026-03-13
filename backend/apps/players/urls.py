from django.urls import path
from django.http import JsonResponse


async def player_list(request):
    return JsonResponse({"results": []})


app_name = "players"

urlpatterns = [
    path("", player_list, name="player-list"),
]
