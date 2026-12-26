from django.contrib import admin

from .models import PlayerProfile


@admin.register(PlayerProfile)
class PlayerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "position", "district", "height_cm", "guardian_agreed", "open_to_trials", "is_visible")
    list_filter = ("guardian_agreed", "position", "district", "gender", "open_to_trials", "is_visible")
    search_fields = ("user__first_name", "user__last_name", "user__username", "current_team")
