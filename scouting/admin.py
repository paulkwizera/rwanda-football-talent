from django.contrib import admin

from .models import ScoutProfile, ShortlistEntry


@admin.register(ScoutProfile)
class ScoutProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "organisation", "district", "is_verified", "created_at")
    list_filter = ("is_verified", "district")
    list_editable = ("is_verified",)
    search_fields = ("organisation", "user__first_name", "user__last_name")


@admin.register(ShortlistEntry)
class ShortlistEntryAdmin(admin.ModelAdmin):
    list_display = ("recruiter", "player", "created_at")
    list_select_related = ("recruiter", "player__user")
    raw_id_fields = ("recruiter", "player")
