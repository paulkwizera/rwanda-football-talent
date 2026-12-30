from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("conversation/<int:pk>/", views.report_conversation, name="conversation"),
    path("trial/<int:pk>/", views.report_trial, name="trial"),
]
