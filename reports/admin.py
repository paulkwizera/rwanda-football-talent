from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import AccountReport


@admin.register(AccountReport)
class AccountReportAdmin(admin.ModelAdmin):
    """The review list. Admins record the outcome but can't change the report."""

    list_display = ("reported", "reason", "reporter", "created_at", "is_handled")
    list_filter = ("is_handled", "reason")
    list_select_related = ("reported", "reporter")
    search_fields = (
        "reported__username", "reported__first_name", "reported__last_name",
        "reporter__username", "reporter__first_name", "reporter__last_name",
    )
    readonly_fields = (
        "reported", "scout_profile", "reporter", "reason", "note",
        "conversation", "trial", "created_at",
    )
    fields = (*readonly_fields, "is_handled", "admin_note")

    @admin.display(description="Verification")
    def scout_profile(self, obj):
        profile = getattr(obj.reported, "scout_profile", None)
        if profile is None:
            return "-"
        return format_html(
            '<a href="{}">{} ({})</a>',
            reverse("admin:scouting_scoutprofile_change", args=[profile.pk]),
            profile.organisation,
            "verified" if profile.is_verified else "not verified",
        )

    def has_add_permission(self, request):
        return False
