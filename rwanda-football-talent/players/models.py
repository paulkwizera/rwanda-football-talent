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
    photo = models.ImageField(upload_to="players/photos/", blank=True)

    # Football basics
    position = models.CharField(max_length=2, choices=POSITIONS)
    secondary_position = models.CharField(max_length=2, choices=POSITIONS, blank=True)
    preferred_foot = models.CharField(max_length=5, choices=FEET, default="right")
    height_cm = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(100), MaxValueValidator(230)],
        help_text="Height in centimetres",
    )
    weight_kg = models.PositiveSmallIntegerField(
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
