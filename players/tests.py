from datetime import date
from io import BytesIO, StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from PIL import Image

from .forms import PlayerProfileForm
from .models import PlayerProfile


def make_upload(name, size):
    buffer = BytesIO()
    Image.new("RGB", size, (32, 96, 61)).save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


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

    def test_uploaded_pictures_are_shrunk(self):
        files = {
            "photo": make_upload("me.png", (2000, 1500)),
            "cover_photo": make_upload("team.png", (4000, 2000)),
        }
        form = PlayerProfileForm(data=form_data(), files=files)
        self.assertTrue(form.is_valid(), form.errors)
        photo = Image.open(form.cleaned_data["photo"])
        cover = Image.open(form.cleaned_data["cover_photo"])
        self.assertEqual(photo.size, (600, 600))  # cropped square
        self.assertEqual(cover.size, (1600, 800))  # same shape, smaller
        self.assertEqual(photo.format, "JPEG")

    def test_non_image_upload_rejected(self):
        files = {"photo": SimpleUploadedFile("virus.png", b"not really an image")}
        form = PlayerProfileForm(data=form_data(), files=files)
        self.assertFalse(form.is_valid())
        self.assertIn("photo", form.errors)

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
