from datetime import date

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .choices import DISTRICTS, FEET, GENDERS, POSITIONS


class PlayerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="player_profile",
    )

    # Personal basics
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDERS)
    nationality = models.CharField(max_length=60, default="Rwandan")
    district = models.CharField(max_length=20, choices=DISTRICTS)

    # Pictures (resized and compressed automatically on upload)
    photo = models.ImageField(
        "Profile picture", upload_to="players/photos/", blank=True,
        help_text="A clear photo of your face. It is cropped to a square.",
    )
    cover_photo = models.ImageField(
        "Cover picture", upload_to="players/covers/", blank=True,
        help_text="A wide photo, e.g. you in action, your team or your pitch.",
    )

    # Football basics
    position = models.CharField(max_length=2, choices=POSITIONS)
    secondary_position = models.CharField(max_length=2, choices=POSITIONS, blank=True)
    preferred_foot = models.CharField(max_length=5, choices=FEET, default="right")
    height_cm = models.PositiveSmallIntegerField(
        "Height (cm)",
        validators=[MinValueValidator(100), MaxValueValidator(230)],
        help_text="Height in centimetres",
    )
    weight_kg = models.PositiveSmallIntegerField(
        "Weight (kg)",
        validators=[MinValueValidator(25), MaxValueValidator(150)],
        help_text="Weight in kilograms",
    )
    current_team = models.CharField(max_length=100, blank=True)

    # Where scouts can come and watch
    training_pitch = models.CharField(
        max_length=150,
        help_text="Where scouts can watch you train, e.g. 'Kimisagara pitch, Nyarugenge'",
    )
    training_days = models.CharField(
        max_length=100, blank=True, help_text="e.g. Mon, Wed, Sat from 4pm"
    )
    bio = models.TextField(max_length=600, blank=True)

    # Players under 18 must give a parent/guardian contact.
    guardian_name = models.CharField(max_length=100, blank=True)
    guardian_phone = models.CharField(max_length=20, blank=True)
    # Set by an admin after calling the guardian. Never let players edit this.
    guardian_agreed = models.BooleanField(
        "Guardian agreed to messages",
        default=False,
        help_text="Tick only after calling the guardian on the number above and they agree "
        "that verified scouts may message this player.",
    )

    open_to_trials = models.BooleanField(default=True)
    is_visible = models.BooleanField(
        default=True, help_text="Show my profile in scout and academy searches"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.user} ({self.get_position_display()})"

    @property
    def age(self):
        today = date.today()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    @property
    def is_minor(self):
        return self.age < 18

    @property
    def can_be_messaged(self):
        """Visible players can be messaged, but under-18s only once an admin
        has recorded that their guardian agreed."""
        if not (self.is_visible and self.user.is_active):
            return False
        return not self.is_minor or self.guardian_agreed

    @property
    def can_be_invited(self):
        """Trial invites follow the message rules, if the player wants trials."""
        return self.open_to_trials and self.can_be_messaged

    @property
    def primary_spot(self):
        """(x, y) of the main position on the mini pitch drawn on the profile."""
        return POSITION_SPOTS.get(self.position)

    @property
    def secondary_spot(self):
        return POSITION_SPOTS.get(self.secondary_position)


# Where each position sits on the mini pitch (SVG viewBox 0 0 100 150,
# own goal at the bottom).
POSITION_SPOTS = {
    "GK": (50, 136),
    "CB": (50, 114),
    "FB": (16, 104),
    "DM": (50, 92),
    "CM": (50, 75),
    "AM": (50, 54),
    "W": (84, 44),
    "ST": (50, 24),
}
