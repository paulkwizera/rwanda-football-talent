from datetime import date
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from players.models import PlayerProfile
from scouting.filters import years_ago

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


class StatsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("boss", password="pass12345!", is_staff=True)

    def add_player(self, username, age, position="ST", district="gasabo", **extra):
        user = User.objects.create_user(username, first_name="Secretname", role="player")
        return PlayerProfile.objects.create(
            user=user, date_of_birth=years_ago(age, date.today()), gender="male",
            district=district, position=position, height_cm=170, weight_kg=60,
            training_pitch="Kimisagara pitch", **extra,
        )

    def get_stats(self):
        self.client.force_login(self.admin)
        return self.client.get(reverse("stats"))

    def test_visitors_are_sent_to_log_in(self):
        response = self.client.get(reverse("stats"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('stats')}")

    def test_only_staff_can_open_it_or_see_the_link(self):
        for role in User.Role.values:
            self.client.force_login(User.objects.create_user(f"a_{role}", role=role))
            self.assertEqual(self.client.get(reverse("stats")).status_code, 403)
            self.assertNotContains(self.client.get(reverse("home")), reverse("stats"))
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("home")), reverse("stats"))

    def test_hidden_players_are_counted_without_names(self):
        self.add_player("p1", 16)
        self.add_player("p2", 16, is_visible=False)
        response = self.get_stats()
        self.assertEqual(response.context["total"], 2)
        self.assertEqual(response.context["visible"], 1)
        self.assertEqual(response.context["hidden"], 1)
        self.assertNotContains(response, "Secretname")

    def test_positions_use_the_main_position_and_keep_zeros(self):
        self.add_player("p1", 16, position="GK", secondary_position="CB")
        rows = dict(self.get_stats().context["positions"])
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows["Goalkeeper"], 1)
        self.assertEqual(rows["Centre-back"], 0)

    def test_districts_are_grouped_with_province_totals(self):
        self.add_player("p1", 16, district="gasabo")
        self.add_player("p2", 16, district="kicukiro")
        self.add_player("p3", 16, district="rusizi")
        provinces = {p["name"]: p for p in self.get_stats().context["provinces"]}
        self.assertEqual(sum(len(p["districts"]) for p in provinces.values()), 30)
        self.assertEqual(provinces["Kigali City"]["total"], 2)
        self.assertEqual(dict(provinces["Kigali City"]["districts"])["Nyarugenge"], 0)
        self.assertEqual(provinces["Western Province"]["total"], 1)

    def test_age_groups_split_on_birthdays(self):
        for age in (12, 13, 14, 15, 17, 20):
            self.add_player(f"p{age}", age)
        self.assertEqual(
            self.get_stats().context["ages"],
            [("Under 13", 1), ("Under 15", 2), ("Under 17", 1), ("Under 20", 1), ("20 and over", 1)],
        )

    def test_ages_outside_the_groups_still_add_up(self):
        self.add_player("young", 7)
        self.add_player("old", 45)
        ages = self.get_stats().context["ages"]
        self.assertEqual(ages[-1], ("Other ages", 2))
        self.assertEqual(sum(count for _, count in ages), 2)

    def test_works_with_no_players(self):
        response = self.get_stats()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total"], 0)

    def test_bars_are_scaled_to_the_largest_group(self):
        for number in range(4):
            self.add_player(f"st{number}", 16, position="ST", district="gasabo")
        self.add_player("gk", 13, position="GK", district="rusizi")
        response = self.get_stats()
        self.assertEqual(response.context["position_max"], 4)
        self.assertEqual(response.context["age_max"], 4)
        # One scale for the whole country, so districts compare across provinces.
        self.assertEqual(response.context["district_max"], 4)
        # The largest and the small group, once in each of the three tables.
        self.assertContains(response, 'style="width: 100%"', count=3)
        self.assertContains(response, 'style="width: 25%"', count=3)

    def test_every_group_has_a_bar_hidden_from_screen_readers(self):
        self.add_player("p1", 16)
        # 8 positions, 5 age groups and 30 districts. Province totals have none.
        self.assertContains(self.get_stats(), '<span class="bar" aria-hidden="true">', count=43)

    def test_bars_are_empty_with_no_players(self):
        self.assertContains(self.get_stats(), 'style="width: 0%"', count=43)
