from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from players.models import PlayerProfile

from .filters import filter_players, years_ago
from .models import ScoutProfile


def make_player(username, dob, position="ST", height=175, **extra):
    user = User.objects.create_user(username=username, password="pass12345!", role="player")
    return PlayerProfile.objects.create(
        user=user,
        date_of_birth=dob,
        gender="male",
        district="gasabo",
        position=position,
        height_cm=height,
        weight_kg=65,
        training_pitch="Kimisagara pitch",
        guardian_name="Parent",
        guardian_phone="0780000000",
        **extra,
    )


class YearsAgoTests(TestCase):
    def test_leap_day(self):
        self.assertEqual(years_ago(1, date(2024, 2, 29)), date(2023, 2, 28))


class FilterPlayersTests(TestCase):
    def setUp(self):
        self.today = date(2026, 6, 1)
        self.striker_16 = make_player("s16", date(2010, 1, 15), "ST", 170)
        self.keeper_19 = make_player("g19", date(2007, 3, 1), "GK", 188)
        self.winger_14 = make_player("w14", date(2012, 5, 31), "W", 160)

    def run_filter(self, **data):
        return set(filter_players(PlayerProfile.objects.all(), data, today=self.today))

    def test_position(self):
        self.assertEqual(self.run_filter(position="GK"), {self.keeper_19})

    def test_age_range_is_inclusive(self):
        self.assertEqual(self.run_filter(age_min=14, age_max=16), {self.striker_16, self.winger_14})

    def test_min_height(self):
        self.assertEqual(self.run_filter(min_height=180), {self.keeper_19})


class SearchAccessTests(TestCase):
    def setUp(self):
        self.player = make_player("p1", date(2005, 1, 1))
        self.scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        ScoutProfile.objects.create(user=self.scout, organisation="APR Academy", district="gasabo")

    def test_players_cannot_search(self):
        self.client.force_login(self.player.user)
        response = self.client.get(reverse("scouting:search"))
        self.assertEqual(response.status_code, 403)

    def test_scout_sees_results(self):
        self.client.force_login(self.scout)
        response = self.client.get(reverse("scouting:search"), {"position": "ST"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total"], 1)

    def test_unverified_scout_cannot_see_contact(self):
        self.client.force_login(self.scout)
        response = self.client.get(reverse("players:detail", args=[self.player.pk]))
        self.assertFalse(response.context["can_see_contact"])

    def test_verified_scout_can_see_contact(self):
        self.scout.scout_profile.is_verified = True
        self.scout.scout_profile.save()
        self.client.force_login(self.scout)
        response = self.client.get(reverse("players:detail", args=[self.player.pk]))
        self.assertTrue(response.context["can_see_contact"])
