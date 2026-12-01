from django.urls import path

from .views import (
    CheckAccusationAPIView,
    CreateGameAPIView,
    EnigmeDetailAPIView,
    EnigmeListAPIView,
    GameDetailAPIView,
)

urlpatterns = [
    path("", EnigmeListAPIView.as_view(), name="enigme-list"),
    path("<int:pk>/", EnigmeDetailAPIView.as_view(), name="enigme-detail"),
    path("<int:pk>/check/", CheckAccusationAPIView.as_view(), name="enigme-check"),
    path("games/create/", CreateGameAPIView.as_view(), name="create-game"),
    path("games/<str:code>/", GameDetailAPIView.as_view(), name="game-detail"),
]
