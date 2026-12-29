from django.conf import settings
from django.db import models
from django.utils import timezone


class TrialInviteQuerySet(models.QuerySet):
    def for_user(self, user):
        """Only the scout and the player on an invite can see it."""
        return self.filter(
            models.Q(recruiter=user) | models.Q(player__user=user)
        ).select_related("recruiter__scout_profile", "player__user")

    def upcoming(self):
        return self.filter(starts_at__gt=timezone.now())

    def active(self):
        """Still to come, and not declined or cancelled."""
        return self.upcoming().filter(
            status__in=[TrialInvite.Status.PENDING, TrialInvite.Status.ACCEPTED]
        )


class TrialInvite(models.Model):
    """A scout or academy inviting a player to a trial.

    The date and venue are never edited: the scout cancels and sends a new
    invite, so nobody is held to details they didn't agree to.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for an answer"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        CANCELLED = "cancelled", "Cancelled"

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trial_invites",
    )
    player = models.ForeignKey(
        "players.PlayerProfile",
        on_delete=models.CASCADE,
        related_name="trial_invites",
    )
    starts_at = models.DateTimeField("Date and time")
    venue = models.CharField(max_length=150, help_text="e.g. Kigali Pelé Stadium, gate 2")
    note = models.TextField(
        max_length=500, blank=True, help_text="What to bring, who to ask for, how long it takes"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    # Set by an admin after calling the guardian about this trial. The
    # agreement on the player's profile only covers messages.
    guardian_agreed = models.BooleanField(
        "Guardian agreed to this trial",
        default=False,
        help_text="Tick only after calling the guardian and they agree to this date and venue.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = TrialInviteQuerySet.as_manager()

    class Meta:
        ordering = ["-starts_at", "-pk"]

    def __str__(self):
        return f"{self.recruiter} invited {self.player.user}"

    @property
    def is_past(self):
        return self.starts_at <= timezone.now()

    @property
    def contact_allowed(self):
        """The same rule as an open conversation, checked every time."""
        return (
            self.recruiter.is_active
            and self.recruiter.is_verified_recruiter
            and self.player.can_be_messaged
        )

    @property
    def is_active(self):
        return not self.is_past and self.status in (self.Status.PENDING, self.Status.ACCEPTED)

    @property
    def is_on_hold(self):
        return self.is_active and not self.contact_allowed

    @property
    def can_accept(self):
        return self.is_active and self.status == self.Status.PENDING and self.contact_allowed

    @property
    def needs_guardian(self):
        """Accepted, but a guardian still has to agree to this trial."""
        return (
            self.status == self.Status.ACCEPTED
            and self.player.is_minor
            and not self.guardian_agreed
        )

    @property
    def is_confirmed(self):
        return (
            self.status == self.Status.ACCEPTED
            and not self.needs_guardian
            and not self.is_on_hold
        )

    @property
    def status_label(self):
        if self.is_on_hold:
            return "On hold"
        if self.status == self.Status.PENDING and self.is_past:
            return "No answer"
        if self.needs_guardian:
            return "Not confirmed" if self.is_past else "Accepted, waiting for guardian"
        if self.is_confirmed:
            return "Confirmed"
        return self.get_status_display()
