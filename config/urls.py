from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import home, photo_credits, stats

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home, name="home"),
    path("photo-credits/", photo_credits, name="photo_credits"),
    path("stats/", stats, name="stats"),
    path("accounts/", include("accounts.urls")),
    path("players/", include("players.urls")),
    path("scouting/", include("scouting.urls")),
    path("videos/", include("videos.urls")),
    path("messages/", include("messaging.urls")),
    path("trials/", include("trials.urls")),
    path("reports/", include("reports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
