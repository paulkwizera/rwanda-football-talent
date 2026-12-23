from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from .views import PHOTO_CREDITS


class PhotoTests(TestCase):
    def test_home_shows_pitch_photos_and_links_to_credits(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "From every pitch in Rwanda")
        self.assertContains(response, "img/photos/hero-800.webp")
        self.assertContains(response, reverse("photo_credits"))

    def test_credits_page_names_every_author_licence_and_source(self):
        response = self.client.get(reverse("photo_credits"))
        for photo in PHOTO_CREDITS:
            self.assertContains(response, photo["author"])
            self.assertContains(response, photo["licence"][1])
            self.assertContains(response, photo["source"])
            self.assertIsNotNone(finders.find(photo["image"]))

    def test_every_photo_file_is_credited(self):
        folder = Path(settings.BASE_DIR) / "static/img/photos"
        files = {p.stem.rsplit("-", 1)[0] for p in folder.glob("*.webp")}
        credited = {Path(c["image"]).stem.rsplit("-", 1)[0] for c in PHOTO_CREDITS}
        self.assertEqual(files, credited)
