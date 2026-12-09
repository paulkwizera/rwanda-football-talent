from django.contrib import admin

from .models import PlayerVideo


@admin.register(PlayerVideo)
class PlayerVideoAdmin(admin.ModelAdmin):
    list_display = ("title", "player", "youtube_id", "created_at")
    search_fields = ("title", "player__user__first_name", "player__user__last_name", "player__user__username")
    raw_id_fields = ("player",)
