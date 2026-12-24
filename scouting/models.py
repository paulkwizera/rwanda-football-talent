from django.conf import settings
from django.db import models
from django.utils import timezone

from players.choices import DISTRICTS


class ScoutProfile(models.Model):
    """Profile for a scout or an academy/club (the user's role says which)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="scout_profile",
    )
    organisation = models.CharField(
        max_length=120, help_text="Academy, club or agency you work for"
    )
    district = models.CharField(max_length=20, choices=DISTRICTS)
    about = models.TextField(max_length=600, blank=True)
    website = models.URLField(blank=True)

    # Set by an admin after checking the scout/academy is genuine.
    # Unverified accounts can search but cannot see contact details.
    is_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.organisation}"


class ShortlistEntry(models.Model):
    """A player saved by a scout or academy, with a private note.

    Only the account that saved the player can see the entry or its note.
    """

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shortlist",
    )
    player = models.ForeignKey(
        "players.PlayerProfile",
        on_delete=models.CASCADE,
        related_name="shortlist_entries",
    )
    note = models.TextField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name_plural = "shortlist entries"
        constraints = [
            models.UniqueConstraint(
                fields=["recruiter", "player"], name="unique_shortlisted_player"
            )
        ]

    def __str__(self):
        return f"{self.recruiter} saved {self.player}"


class ProfileView(models.Model):
    """The latest time a scout or academy opened a player's profile.

    One row per pair, so each account counts once however often it visits.
    Players only ever see the total, never who looked.
    """

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile_views",
    )
    player = models.ForeignKey(
        "players.PlayerProfile",
        on_delete=models.CASCADE,
        related_name="profile_views",
    )
    last_viewed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-last_viewed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["recruiter", "player"], name="unique_profile_view"
            )
        ]

    def __str__(self):
        return f"{self.recruiter} viewed {self.player}"
