from django.urls import path

from . import views

app_name = "scouting"

urlpatterns = [
    path("search/", views.search, name="search"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
]
