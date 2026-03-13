from django.http import JsonResponse
from asgiref.sync import sync_to_async
from apps.teams.models import Team

@sync_to_async
def get_all_teams():
    return list(Team.objects.all().order_by('name'))

async def team_list(request):
    """
    Async view to get all teams
    """
    if request.method == "GET":
        teams = await get_all_teams()
        data = [
            {
                "id": t.id,
                "name": t.name,
                "api_football_id": t.api_football_id,
                "logo_url": t.logo_url,
                "stadium_name": t.stadium_name
            }
            for t in teams
        ]
        return JsonResponse({"results": data})
    
    return JsonResponse({"error": "Method not allowed"}, status=405)
