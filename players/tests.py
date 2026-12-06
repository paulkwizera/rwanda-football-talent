from datetime import date
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .forms import PlayerProfileForm
from .models import PlayerProfile


def form_data(**overrides):
    data = {
        "date_of_birth": "2000-01-01",
        "gender": "male",
        "nationality": "Rwandan",
        "district": "huye",
        "position": "CM",
        "preferred_foot": "right",
        "height_cm": 175,
        "weight_kg": 68,
        "training_pitch": "Huye stadium",
        "open_to_trials": True,
        "is_visible": True,
    }
    data.update(overrides)
    return data


class PlayerProfileFormTests(TestCase):
    def test_adult_does_not_need_guardian(self):
        self.assertTrue(PlayerProfileForm(data=form_data()).is_valid())

    def test_minor_needs_guardian(self):
        dob = date(date.today().year - 15, 1, 1).isoformat()
        form = PlayerProfileForm(data=form_data(date_of_birth=dob))
        self.assertFalse(form.is_valid())
        self.assertIn("guardian_name", form.errors)
        self.assertIn("guardian_phone", form.errors)

    def test_future_birthday_rejected(self):
        dob = date(date.today().year + 1, 1, 1).isoformat()
        form = PlayerProfileForm(data=form_data(date_of_birth=dob))
        self.assertFalse(form.is_valid())


class SeedPlayersCommandTests(TestCase):
    def seed(self, **options):
        call_command("seed_players", stdout=StringIO(), seed=1, **options)

    def test_creates_requested_number_of_players(self):
        self.seed(count=10)
        self.assertEqual(PlayerProfile.objects.count(), 10)

    def test_sample_players_pass_profile_rules(self):
        self.seed(count=20)
        for player in PlayerProfile.objects.all():
            self.assertTrue(12 <= player.age <= 23)
            if player.is_minor:
                self.assertTrue(player.guardian_name and player.guardian_phone)

    def test_clear_replaces_old_sample_players(self):
        self.seed(count=5)
        self.seed(count=3, clear=True)
        self.assertEqual(PlayerProfile.objects.count(), 3)
