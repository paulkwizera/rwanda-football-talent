from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Every account is either a player, a scout or an academy/club."""

    class Role(models.TextChoices):
        PLAYER = "player", "Player"
        SCOUT = "scout", "Scout"
        ACADEMY = "academy", "Academy / Club"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PLAYER)
    phone = models.CharField(max_length=20, blank=True)

    @property
    def is_player(self):
        return self.role == self.Role.PLAYER

    @property
    def is_recruiter(self):
        return self.role in (self.Role.SCOUT, self.Role.ACADEMY)

    @property
    def is_verified_recruiter(self):
        """Only verified scouts/academies can see players' contact details."""
        profile = getattr(self, "scout_profile", None)
        return bool(self.is_recruiter and profile and profile.is_verified)

    def __str__(self):
        return self.get_full_name() or self.username
