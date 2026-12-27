from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """Messages between one scout or academy and one player."""

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    player = models.ForeignKey(
        "players.PlayerProfile",
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["recruiter", "player"], name="unique_conversation")
        ]

    def __str__(self):
        return f"{self.recruiter} and {self.player.user}"

    @property
    def is_open(self):
        """Whether new messages are allowed. Checked every time, because a scout
        can lose verification or a guardian can change their mind."""
        return (
            self.recruiter.is_active
            and self.recruiter.is_verified_recruiter
            and self.player.can_be_messaged
        )


class MessageQuerySet(models.QuerySet):
    def unread_for(self, user):
        """Messages sent to this user that they haven't opened yet."""
        return self.filter(
            models.Q(conversation__recruiter=user) | models.Q(conversation__player__user=user),
            read_at__isnull=True,
        ).exclude(sender=user)


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="thread"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    body = models.TextField("Message", max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    # When the other person first opened it. The sender is not shown this.
    read_at = models.DateTimeField(null=True, blank=True, editable=False)

    objects = MessageQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"{self.sender}: {self.body[:40]}"
