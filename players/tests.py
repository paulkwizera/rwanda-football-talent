from datetime import date

from django.test import TestCase

from .forms import PlayerProfileForm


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
