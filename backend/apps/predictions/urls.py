from django.urls import path
from .views import match_prediction_detail

app_name = "predictions"

urlpatterns = [
    path("<int:match_id>/", match_prediction_detail, name="match-prediction-detail"),
]
