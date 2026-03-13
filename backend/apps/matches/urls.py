from django.urls import path
from .views import match_list

app_name = 'matches'

urlpatterns = [
    path('', match_list, name='match-list'),
]
