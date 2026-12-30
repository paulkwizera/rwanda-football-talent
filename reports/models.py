from django.conf import settings
from django.db import models


class AccountReport(models.Model):
    """A player telling the admins about a scout or academy.

    A report changes nothing by itself: an admin reads it and decides.
    The scout is never told about it.
    """

    class Reason(models.TextChoices):
        ALONE = "alone", "Asked to meet me alone"
        MONEY = "money", "Asked for money"
        PHOTOS = "photos", "Asked for private photos"
        RUDE = "rude", "Rude, threatening or sexual messages"
        FAKE = "fake", "Not who they say they are"
        OTHER = "other", "Something else"

    # Kept if the player's account is deleted, so the warning isn't lost.
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="reports_sent",
    )
    reported = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports_received",
    )
    # Where the player tapped "Report": one of these two.
    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.SET_NULL, null=True, blank=True
    )
    trial = models.ForeignKey(
        "trials.TrialInvite", on_delete=models.SET_NULL, null=True, blank=True
    )
    reason = models.CharField("What happened?", max_length=10, choices=Reason.choices)
    note = models.TextField(
        "Tell us more", max_length=1000, blank=True, help_text="Who, when and what they said. This helps us act faster."
    )
    is_handled = models.BooleanField(
        "Handled", default=False, help_text="Tick when you have looked into this report."
    )
    admin_note = models.TextField(
        blank=True, help_text="What you found and did. Only admins see this."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_handled", "-created_at", "-pk"]

    def __str__(self):
        return f"Report about {self.reported}"
