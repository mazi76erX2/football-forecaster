from django.urls import path
from django.http import JsonResponse


def oauth_login_stub(request):
    return JsonResponse({"detail": "Google OAuth login goes here"})


def oauth_callback_stub(request):
    return JsonResponse(
        {
            "detail": "Google OAuth OIDC token exchange goes here",
            "token": "jwt-token-here",
        }
    )


app_name = "accounts"

urlpatterns = [
    path("login/google/", oauth_login_stub, name="google-login"),
    path("callback/google/", oauth_callback_stub, name="google-callback"),
]
