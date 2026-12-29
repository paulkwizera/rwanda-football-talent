from datetime import date

from django.contrib import admin

from .models import TrialInvite


def youngest_adult_birthday():
    today = date.today()
    try:
        return today.replace(year=today.year - 18)
    except ValueError:  # 29 February
        return today.replace(year=today.year - 18, day=28)


class GuardianCallFilter(admin.SimpleListFilter):
    title = "guardian call"
    parameter_name = "guardian_call"

    def lookups(self, request, model_admin):
        return [("needed", "Needs a call")]

    def queryset(self, request, queryset):
        if self.value() == "needed":
            return queryset.upcoming().filter(
                status=TrialInvite.Status.ACCEPTED,
                guardian_agreed=False,
                player__date_of_birth__gt=youngest_adult_birthday(),
            )
        return queryset


@admin.register(TrialInvite)
class TrialInviteAdmin(admin.ModelAdmin):
    """Admins can read every invite, but only record the guardian's agreement."""

    list_display = ("player", "recruiter", "starts_at", "venue", "status", "guardian_agreed")
    list_filter = (GuardianCallFilter, "status", "guardian_agreed")
    list_select_related = ("recruiter", "player__user")
    search_fields = (
        "recruiter__username", "recruiter__first_name", "recruiter__last_name",
        "player__user__username", "player__user__first_name", "player__user__last_name",
    )
    readonly_fields = (
        "player", "player_age", "guardian_name", "guardian_phone",
        "recruiter", "starts_at", "venue", "note", "status", "created_at",
    )
    fields = (*readonly_fields, "guardian_agreed")

    @admin.display(description="Player's age")
    def player_age(self, obj):
        return obj.player.age

    @admin.display(description="Guardian")
    def guardian_name(self, obj):
        return obj.player.guardian_name or "-"

    @admin.display(description="Guardian's phone")
    def guardian_phone(self, obj):
        return obj.player.guardian_phone or "-"

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change):
        # Only the tick, so an answer given while this page was open is kept.
        obj.save(update_fields=["guardian_agreed"])
