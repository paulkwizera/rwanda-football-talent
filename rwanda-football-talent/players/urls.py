from django.urls import path

from . import views

app_name = "players"

urlpatterns = [
    path("me/", views.my_profile, name="my_profile"),
    path("me/edit/", views.edit_profile, name="edit_profile"),
    path("<int:pk>/", views.player_detail, name="detail"),
]
