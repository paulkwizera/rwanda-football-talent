from django.contrib import admin

from .models import ScoutProfile


@admin.register(ScoutProfile)
class ScoutProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "organisation", "district", "is_verified", "created_at")
    list_filter = ("is_verified", "district")
    list_editable = ("is_verified",)
    search_fields = ("organisation", "user__first_name", "user__last_name")
