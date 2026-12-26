from django.contrib import admin

from .models import Conversation, Message


class ReadOnlyMixin:
    """Admins can read conversations to keep players safe, but not change them."""

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class MessageInline(ReadOnlyMixin, admin.TabularInline):
    model = Message
    fields = ("created_at", "sender", "body")
    readonly_fields = fields
    can_delete = False
    extra = 0


@admin.register(Conversation)
class ConversationAdmin(ReadOnlyMixin, admin.ModelAdmin):
    list_display = ("recruiter", "player", "created_at")
    list_select_related = ("recruiter", "player__user")
    search_fields = (
        "recruiter__username", "recruiter__first_name", "recruiter__last_name",
        "player__user__username", "player__user__first_name", "player__user__last_name",
    )
    inlines = [MessageInline]
