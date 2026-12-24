from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from players.models import PlayerProfile

from .filters import filter_players, years_ago
from .models import ProfileView, ScoutProfile, ShortlistEntry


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


class SortSearchTests(TestCase):
    def setUp(self):
        # Created oldest to newest; each sort gives a different order.
        self.tall = make_player("tall", date(2006, 1, 1), height=190)
        self.young = make_player("young", date(2011, 1, 1), height=160)
        self.new = make_player("new", date(2008, 1, 1), "GK", height=175)
        self.tall.save()  # now the most recently updated
        scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        ScoutProfile.objects.create(user=scout, organisation="APR Academy", district="gasabo")
        self.client.force_login(scout)

    def results(self, **params):
        return list(self.client.get(reverse("scouting:search"), params).context["page"])

    def test_default_is_recently_updated(self):
        self.assertEqual(self.results(), [self.tall, self.new, self.young])

    def test_newest(self):
        self.assertEqual(self.results(sort="newest"), [self.new, self.young, self.tall])

    def test_youngest(self):
        self.assertEqual(self.results(sort="youngest"), [self.young, self.new, self.tall])

    def test_tallest(self):
        self.assertEqual(self.results(sort="tallest"), [self.tall, self.new, self.young])

    def test_sort_works_with_filters(self):
        self.assertEqual(self.results(sort="youngest", position="ST"), [self.young, self.tall])

    def test_sort_is_kept_between_pages(self):
        response = self.client.get(reverse("scouting:search"), {"sort": "tallest", "page": 1})
        self.assertEqual(response.context["querystring"], "sort=tallest")


class RoleDashboardTests(TestCase):
    """After login, players, scouts and academies each get their own screen."""

    def setUp(self):
        self.player = make_player("p1", years_ago(16))  # always 16, whatever today is
        self.scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        ScoutProfile.objects.create(user=self.scout, organisation="Free agent", district="huye")
        self.academy = User.objects.create_user(username="acad", password="pass12345!", role="academy")
        ScoutProfile.objects.create(user=self.academy, organisation="APR Academy", district="gasabo")

    def dashboard_for(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("accounts:dashboard"))

    def test_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "scout", "password": "pass12345!"}
        )
        self.assertRedirects(response, reverse("accounts:dashboard"), fetch_redirect_response=False)

    def test_each_role_sees_its_own_screen(self):
        expected = {
            self.player.user: "players/dashboard.html",
            self.scout: "scouting/dashboard_scout.html",
            self.academy: "scouting/dashboard_academy.html",
        }
        for user, template in expected.items():
            with self.subTest(role=user.role):
                response = self.dashboard_for(user)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template)

    def test_academy_sees_players_in_its_district(self):
        response = self.dashboard_for(self.academy)
        self.assertEqual(response.context["nearby_count"], 1)  # p1 trains in Gasabo
        under_17 = next(g for g in response.context["age_groups"] if g["label"] == "Under 17")
        self.assertEqual(under_17["count"], 1)

    def test_scout_without_profile_is_sent_to_fill_it_in(self):
        new_scout = User.objects.create_user(username="new", password="pass12345!", role="scout")
        response = self.dashboard_for(new_scout)
        self.assertRedirects(response, reverse("scouting:edit_profile"))

    def test_player_dashboard_shows_completeness(self):
        response = self.dashboard_for(self.player.user)
        self.assertEqual(response.context["completeness"], 0)


class ShortlistTests(TestCase):
    def setUp(self):
        self.player = make_player("p1", date(2005, 1, 1))
        self.other_player = make_player("p2", date(2006, 1, 1))
        self.scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        ScoutProfile.objects.create(user=self.scout, organisation="APR Academy", district="gasabo")
        self.rival = User.objects.create_user(username="rival", password="pass12345!", role="academy")
        self.client.force_login(self.scout)

    def add(self, player):
        return self.client.post(reverse("scouting:shortlist_add", args=[player.pk]))

    def remove(self, player, **data):
        return self.client.post(reverse("scouting:shortlist_remove", args=[player.pk]), data)

    def saved(self):
        return list(self.client.get(reverse("scouting:shortlist")).context["page"])

    def test_saved_players_are_listed_newest_first(self):
        self.assertRedirects(
            self.add(self.player), reverse("players:detail", args=[self.player.pk])
        )
        self.add(self.other_player)
        self.assertEqual(self.saved(), [self.other_player, self.player])

    def test_saving_twice_keeps_one_entry(self):
        self.add(self.player)
        self.add(self.player)
        self.assertEqual(ShortlistEntry.objects.count(), 1)

    def test_remove(self):
        self.add(self.player)
        self.assertRedirects(self.remove(self.player), reverse("scouting:shortlist"))
        self.assertEqual(self.saved(), [])

    def test_remove_from_profile_returns_to_profile(self):
        self.add(self.player)
        self.assertRedirects(
            self.remove(self.player, next="profile"),
            reverse("players:detail", args=[self.player.pk]),
        )

    def test_shortlists_are_private_to_each_account(self):
        ShortlistEntry.objects.create(recruiter=self.rival, player=self.player)
        self.assertEqual(self.saved(), [])
        self.remove(self.player)
        self.assertTrue(ShortlistEntry.objects.filter(recruiter=self.rival).exists())

    def test_hidden_players_cannot_be_saved_and_leave_the_list(self):
        self.add(self.player)
        for player in (self.player, self.other_player):
            player.is_visible = False
            player.save()
        self.assertEqual(self.saved(), [])
        self.assertEqual(self.add(self.other_player).status_code, 404)

    def test_players_cannot_use_shortlists(self):
        self.client.force_login(self.player.user)
        self.assertEqual(self.client.get(reverse("scouting:shortlist")).status_code, 403)
        self.assertEqual(self.add(self.other_player).status_code, 403)

    def test_saving_needs_post(self):
        url = reverse("scouting:shortlist_add", args=[self.player.pk])
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_profile_button_and_search_show_saved_state(self):
        profile_url = reverse("players:detail", args=[self.player.pk])
        self.assertContains(self.client.get(profile_url), "Save to shortlist")
        self.add(self.player)
        self.assertContains(self.client.get(profile_url), "Remove from shortlist")
        results = self.client.get(reverse("scouting:search")).context["page"]
        self.assertEqual({p.pk for p in results if p.is_saved}, {self.player.pk})


class ShortlistNoteTests(TestCase):
    def setUp(self):
        self.player = make_player("p1", date(2005, 1, 1))
        self.scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        self.rival = User.objects.create_user(username="rival", password="pass12345!", role="academy")
        self.entry = ShortlistEntry.objects.create(recruiter=self.scout, player=self.player)
        self.profile_url = reverse("players:detail", args=[self.player.pk])
        self.client.force_login(self.scout)

    def save_note(self, text):
        return self.client.post(
            reverse("scouting:shortlist_note", args=[self.player.pk]), {"note": text}
        )

    def saved_note(self):
        self.entry.refresh_from_db()
        return self.entry.note

    def test_note_shows_on_profile_and_shortlist(self):
        self.assertRedirects(self.save_note("Fast, weak left foot"), self.profile_url)
        self.assertContains(self.client.get(self.profile_url), "Fast, weak left foot")
        self.assertContains(self.client.get(reverse("scouting:shortlist")), "Fast, weak left foot")

    def test_empty_note_clears_it(self):
        self.save_note("Old note")
        self.save_note("")
        self.assertEqual(self.saved_note(), "")

    def test_too_long_note_is_rejected(self):
        self.save_note("Keep me")
        self.save_note("x" * 1001)
        self.assertEqual(self.saved_note(), "Keep me")

    def test_line_breaks_count_as_one_character(self):
        self.save_note("a\r\n" * 500)  # 1000 characters in the browser
        self.assertTrue(self.saved_note().startswith("a\na"))

    def test_note_is_hidden_from_other_recruiters(self):
        self.save_note("Secret plan")
        ShortlistEntry.objects.create(recruiter=self.rival, player=self.player, note="Rival note")
        self.client.force_login(self.rival)
        for url in (self.profile_url, reverse("scouting:shortlist")):
            response = self.client.get(url)
            self.assertContains(response, "Rival note")
            self.assertNotContains(response, "Secret plan")

    def test_note_is_hidden_from_the_player(self):
        self.save_note("Secret plan")
        self.client.force_login(self.player.user)
        for url in (self.profile_url, reverse("players:my_profile")):
            self.assertNotContains(self.client.get(url), "Secret plan")
        self.assertEqual(self.save_note("Hacked").status_code, 403)

    def test_cannot_write_a_note_without_saving_the_player(self):
        self.client.force_login(self.rival)
        self.assertEqual(self.save_note("Hello").status_code, 404)
        self.assertEqual(self.saved_note(), "")
        self.assertNotContains(self.client.get(self.profile_url), "Private note")

    def test_note_is_escaped(self):
        self.save_note("<script>alert(1)</script>")
        for url in (self.profile_url, reverse("scouting:shortlist")):
            self.assertNotContains(self.client.get(url), "<script>alert(1)")


class TopBarOrganisationTests(TestCase):
    """The top bar shows a recruiter's organisation and whether they are verified."""

    def setUp(self):
        self.scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        self.client.force_login(self.scout)

    def test_no_profile_yet_shows_plain_link(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "My scout profile")
        self.assertNotContains(response, "nav-org-name")

    def test_unverified_scout_sees_organisation_and_waiting_badge(self):
        ScoutProfile.objects.create(user=self.scout, organisation="Kigali Stars Academy", district="gasabo")
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Kigali Stars Academy")
        self.assertContains(response, "Not verified yet")
        self.assertNotContains(response, "</svg> Verified</span>")

    def test_verified_scout_sees_verified_badge(self):
        ScoutProfile.objects.create(user=self.scout, organisation="Kigali Stars Academy", district="gasabo", is_verified=True)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Kigali Stars Academy")
        self.assertContains(response, "Verified</span>")
        self.assertNotContains(response, "Not verified yet")

    def test_organisation_name_is_escaped(self):
        ScoutProfile.objects.create(user=self.scout, organisation="<b>Club</b>", district="gasabo")
        response = self.client.get(reverse("home"))
        self.assertContains(response, "&lt;b&gt;Club&lt;/b&gt;")

    def test_players_do_not_see_it(self):
        player = User.objects.create_user(username="p", password="pass12345!", role="player")
        self.client.force_login(player)
        self.assertNotContains(self.client.get(reverse("home")), "nav-org")


class ProfileViewTests(TestCase):
    """Players see how many scouts looked at them this week, but never who."""

    def setUp(self):
        self.player = make_player("p1", date(2005, 1, 1))
        self.scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        ScoutProfile.objects.create(user=self.scout, organisation="Kigali Scouts", district="gasabo")
        self.academy = User.objects.create_user(username="acad", password="pass12345!", role="academy")

    def visit(self, user, player=None):
        self.client.force_login(user)
        return self.client.get(reverse("players:detail", args=[(player or self.player).pk]))

    def dashboard(self):
        self.client.force_login(self.player.user)
        return self.client.get(reverse("accounts:dashboard"))

    def test_no_views_yet(self):
        response = self.dashboard()
        self.assertEqual(response.context["views_this_week"], 0)
        self.assertContains(response, "No scouts have viewed your profile this week")

    def test_each_scout_or_academy_counts_once(self):
        self.visit(self.scout)
        self.visit(self.scout)
        self.assertContains(self.dashboard(), "1 scout or academy viewed your profile this week")
        self.visit(self.academy)
        self.assertContains(self.dashboard(), "2 scouts and academies viewed your profile this week")

    def test_own_visits_do_not_count(self):
        self.visit(self.player.user)
        self.client.get(reverse("players:my_profile"))
        self.assertFalse(ProfileView.objects.exists())

    def test_other_players_and_hidden_profiles_do_not_count(self):
        hidden = make_player("p2", date(2006, 1, 1), is_visible=False)
        self.assertEqual(self.visit(hidden.user).status_code, 404)
        self.assertEqual(self.visit(self.scout, hidden).status_code, 404)
        self.assertFalse(ProfileView.objects.exists())

    def test_old_views_drop_out_and_a_new_visit_counts_again(self):
        self.visit(self.scout)
        ProfileView.objects.update(last_viewed_at=timezone.now() - timedelta(days=8))
        self.assertEqual(self.dashboard().context["views_this_week"], 0)
        self.visit(self.scout)
        self.assertEqual(self.dashboard().context["views_this_week"], 1)

    def test_views_of_other_players_are_not_mixed_in(self):
        self.visit(self.scout, make_player("p2", date(2006, 1, 1)))
        self.assertEqual(self.dashboard().context["views_this_week"], 0)

    def test_player_is_not_told_who_looked(self):
        self.visit(self.scout)
        response = self.dashboard()
        self.assertNotContains(response, "Kigali Scouts")
        self.assertNotContains(response, self.scout.username + "<")
