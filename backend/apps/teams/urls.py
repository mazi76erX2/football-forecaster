from django.urls import path
from .views import team_list

app_name = 'teams'

urlpatterns = [
    path('', team_list, name='team-list'),
]
