from django.urls import path

from . import views

app_name = "videos"

urlpatterns = [
    path("add/", views.add_video, name="add"),
    path("<int:pk>/delete/", views.delete_video, name="delete"),
]
