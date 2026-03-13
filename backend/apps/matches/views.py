from django.http import JsonResponse
from asgiref.sync import sync_to_async
from apps.matches.models import Match


@sync_to_async
def get_all_matches():
    # Evaluate query and load list (to prevent lazy evaluation issues in async)
    return list(
        Match.objects.select_related("home_team", "away_team")
        .all()
        .order_by("-date")[:50]
    )


async def match_list(request):
    """
    Async view to get recent or upcoming matches
    """
    if request.method == "GET":
        matches = await get_all_matches()
        data = [
            {
                "id": m.id,
                "home_team": m.home_team.name,
                "away_team": m.away_team.name,
                "date": m.date,
                "status": m.status,
                "home_score": m.home_score,
                "away_score": m.away_score,
            }
            for m in matches
        ]
        return JsonResponse({"results": data})

    return JsonResponse({"error": "Method not allowed"}, status=405)
