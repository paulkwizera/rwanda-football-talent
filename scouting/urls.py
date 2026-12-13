from django.urls import path

from . import views

app_name = "scouting"

urlpatterns = [
    path("search/", views.search, name="search"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("shortlist/", views.shortlist, name="shortlist"),
    path("shortlist/<int:player_pk>/add/", views.shortlist_add, name="shortlist_add"),
    path("shortlist/<int:player_pk>/remove/", views.shortlist_remove, name="shortlist_remove"),
    path("shortlist/<int:player_pk>/note/", views.shortlist_note, name="shortlist_note"),
]
