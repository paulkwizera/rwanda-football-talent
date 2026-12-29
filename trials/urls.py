from django.urls import path

from . import views

app_name = "trials"

urlpatterns = [
    path("", views.invite_list, name="list"),
    path("new/<int:player_pk>/", views.invite, name="invite"),
    path("<int:pk>/accept/", views.accept, name="accept"),
    path("<int:pk>/decline/", views.decline, name="decline"),
    path("<int:pk>/cancel/", views.cancel, name="cancel"),
]
