from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from messaging.models import Conversation
from messaging.tests import make_player, make_scout
from players.forms import PlayerProfileForm

from .models import TrialInvite

Status = TrialInvite.Status


class TrialTestCase(TestCase):
    def setUp(self):
        self.scout = make_scout("scout")
        self.adult = make_player("adult")
        self.minor = make_player("minor", age=15, guardian_agreed=True)

    def make_invite(self, player=None, days=3, **extra):
        return TrialInvite.objects.create(
            recruiter=self.scout,
            player=player or self.adult,
            starts_at=timezone.now() + timedelta(days=days),
            venue="Amahoro Stadium",
            **extra,
        )

    def send(self, player, days=3, **extra):
        starts_at = timezone.localtime() + timedelta(days=days)
        data = {"starts_at": starts_at.strftime("%Y-%m-%dT%H:%M"), "venue": "Amahoro Stadium"}
        return self.client.post(reverse("trials:invite", args=[player.pk]), {**data, **extra})

    def act(self, action, invite, user):
        self.client.force_login(user)
        response = self.client.post(reverse(f"trials:{action}", args=[invite.pk]))
        invite.refresh_from_db()
        return response

    def list_page(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("trials:list"))


class SendInviteTests(TrialTestCase):
    def test_verified_scout_can_invite(self):
        self.client.force_login(self.scout)
        self.assertRedirects(self.send(self.adult), reverse("trials:list"))
        invite = TrialInvite.objects.get()
        self.assertEqual((invite.recruiter, invite.player), (self.scout, self.adult))
        self.assertEqual(invite.status, Status.PENDING)

    def test_unverified_scout_and_players_cannot(self):
        for user in (make_scout("new", verified=False), self.adult.user):
            self.client.force_login(user)
            self.assertEqual(self.send(self.minor).status_code, 403)
        self.assertFalse(TrialInvite.objects.exists())

    def test_logged_out_goes_to_login(self):
        self.assertIn(reverse("accounts:login"), self.send(self.adult).url)

    def test_players_who_cannot_be_invited(self):
        self.client.force_login(self.scout)
        closed = make_player("closed", open_to_trials=False)
        no_agreement = make_player("noagreement", age=15)
        for player in (closed, no_agreement):
            self.assertRedirects(
                self.send(player), reverse("players:detail", args=[player.pk])
            )
        self.assertEqual(self.send(make_player("hidden", is_visible=False)).status_code, 404)
        self.assertFalse(TrialInvite.objects.exists())

    def test_past_date_is_refused(self):
        self.client.force_login(self.scout)
        self.assertContains(self.send(self.adult, days=-1), "in the future")
        self.assertFalse(TrialInvite.objects.exists())

    def test_one_waiting_invite_per_scout_and_player(self):
        self.client.force_login(self.scout)
        self.send(self.adult)
        self.send(self.adult)
        self.assertEqual(TrialInvite.objects.count(), 1)

    def test_can_invite_again_after_an_answer_or_a_missed_date(self):
        self.make_invite(status=Status.DECLINED)
        self.make_invite(days=-1)
        self.client.force_login(self.scout)
        self.send(self.adult)
        self.assertEqual(TrialInvite.objects.count(), 3)

    def test_scout_cannot_set_the_guardian_tick_or_status(self):
        self.client.force_login(self.scout)
        self.send(self.minor, guardian_agreed="on", status="accepted")
        invite = TrialInvite.objects.get()
        self.assertFalse(invite.guardian_agreed)
        self.assertEqual(invite.status, Status.PENDING)

    def test_buttons_follow_the_rules(self):
        url = reverse("trials:invite", args=[self.adult.pk])
        chat = Conversation.objects.create(recruiter=self.scout, player=self.adult)
        pages = [
            reverse("players:detail", args=[self.adult.pk]),
            reverse("messaging:conversation", args=[chat.pk]),
        ]
        self.client.force_login(self.scout)
        for page in pages:
            self.assertContains(self.client.get(page), url)
        self.adult.open_to_trials = False
        self.adult.save()
        for page in pages:
            self.assertNotContains(self.client.get(page), url)


class AnswerTests(TrialTestCase):
    def test_adult_accepting_confirms_it(self):
        invite = self.make_invite()
        self.act("accept", invite, self.adult.user)
        self.assertEqual(invite.status, Status.ACCEPTED)
        self.assertEqual(invite.status_label, "Confirmed")

    def test_minor_accepting_waits_for_the_guardian(self):
        invite = self.make_invite(self.minor)
        self.act("accept", invite, self.minor.user)
        self.assertEqual(invite.status, Status.ACCEPTED)
        self.assertFalse(invite.is_confirmed)
        self.assertContains(self.list_page(self.scout), "Accepted, waiting for guardian")
        invite.guardian_agreed = True
        self.assertTrue(invite.is_confirmed)

    def test_player_can_decline_and_pull_out(self):
        for status in (Status.PENDING, Status.ACCEPTED):
            invite = self.make_invite(status=status)
            self.act("decline", invite, self.adult.user)
            self.assertEqual(invite.status, Status.DECLINED)

    def test_scout_can_cancel(self):
        for status in (Status.PENDING, Status.ACCEPTED):
            invite = self.make_invite(status=status)
            self.act("cancel", invite, self.scout)
            self.assertEqual(invite.status, Status.CANCELLED)

    def test_closed_invites_stay_closed(self):
        for status in (Status.DECLINED, Status.CANCELLED):
            invite = self.make_invite(status=status)
            self.act("accept", invite, self.adult.user)
            self.act("decline", invite, self.adult.user)
            self.act("cancel", invite, self.scout)
            self.assertEqual(invite.status, status)

    def test_nothing_changes_after_the_start(self):
        invite = self.make_invite(days=-1)
        self.act("accept", invite, self.adult.user)
        self.act("decline", invite, self.adult.user)
        self.act("cancel", invite, self.scout)
        self.assertEqual(invite.status, Status.PENDING)
        self.assertEqual(invite.status_label, "No answer")

    def test_outsiders_and_the_wrong_side_cannot_act(self):
        invite = self.make_invite()
        other = make_player("other").user
        self.assertEqual(self.act("accept", invite, other).status_code, 404)
        self.assertEqual(self.act("decline", invite, other).status_code, 404)
        self.assertEqual(self.act("cancel", invite, make_scout("rival")).status_code, 404)
        self.assertEqual(self.act("accept", invite, self.scout).status_code, 403)
        self.assertEqual(self.act("cancel", invite, self.adult.user).status_code, 403)
        self.assertEqual(invite.status, Status.PENDING)

    def test_links_cannot_answer(self):
        invite = self.make_invite()
        self.client.force_login(self.adult.user)
        response = self.client.get(reverse("trials:accept", args=[invite.pk]))
        self.assertEqual(response.status_code, 405)


class OnHoldTests(TrialTestCase):
    def assert_on_hold(self, invite):
        invite = TrialInvite.objects.get(pk=invite.pk)
        self.assertEqual(invite.status_label, "On hold")
        self.assertFalse(invite.is_confirmed)
        self.act("accept", invite, invite.player.user)
        self.assertEqual(invite.status, Status.PENDING)

    def test_scout_loses_verification(self):
        invite = self.make_invite()
        self.scout.scout_profile.is_verified = False
        self.scout.scout_profile.save()
        self.assert_on_hold(invite)

    def test_guardian_withdraws(self):
        invite = self.make_invite(self.minor)
        self.minor.guardian_agreed = False
        self.minor.save()
        self.assert_on_hold(invite)

    def test_confirmed_trial_goes_on_hold_too(self):
        invite = self.make_invite(self.minor, status=Status.ACCEPTED, guardian_agreed=True)
        self.minor.guardian_agreed = False
        self.minor.save()
        self.assertContains(self.list_page(self.minor.user), "This trial is on hold")
        self.assertFalse(TrialInvite.objects.get(pk=invite.pk).is_confirmed)


class GuardianChangeTests(TrialTestCase):
    def save_profile(self, **changes):
        form = PlayerProfileForm(instance=self.minor)
        data = {k: v for k, v in form.initial.items() if v and k not in ("photo", "cover_photo")}
        self.client.force_login(self.minor.user)
        response = self.client.post(reverse("players:edit_profile"), {**data, **changes})
        self.assertEqual(response.status_code, 302)

    def test_new_guardian_must_agree_again(self):
        invite = self.make_invite(self.minor, status=Status.ACCEPTED, guardian_agreed=True)
        self.save_profile(bio="Hello")
        invite.refresh_from_db()
        self.assertTrue(invite.guardian_agreed)
        self.save_profile(guardian_phone="0780000099")
        invite.refresh_from_db()
        self.assertFalse(invite.guardian_agreed)


class ListAndBadgeTests(TrialTestCase):
    def test_only_own_invites_are_listed(self):
        self.make_invite()
        self.assertContains(self.list_page(self.adult.user), "Amahoro Stadium")
        self.assertContains(self.list_page(self.scout), "Amahoro Stadium")
        self.assertNotContains(self.list_page(self.minor.user), "Amahoro Stadium")
        self.assertNotContains(self.list_page(make_scout("rival")), "Amahoro Stadium")

    def test_guardian_contact_is_for_verified_scouts(self):
        self.make_invite(self.minor)
        self.assertContains(self.list_page(self.scout), "0780000001")
        self.assertNotContains(self.list_page(self.minor.user), "0780000001")
        self.scout.scout_profile.is_verified = False
        self.scout.scout_profile.save()
        self.assertNotContains(self.list_page(User.objects.get(pk=self.scout.pk)), "0780000001")

    def test_text_is_escaped(self):
        self.make_invite(note="<script>x</script>")
        self.assertNotContains(self.list_page(self.adult.user), "<script>x</script>")

    def test_badge_counts_only_invites_the_player_can_answer(self):
        invite = self.make_invite()
        self.make_invite(status=Status.ACCEPTED)
        self.make_invite(days=-1)
        self.client.force_login(self.adult.user)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["waiting_trials"], 1)
        self.assertContains(response, "waiting for your answer")
        self.act("decline", invite, self.adult.user)
        self.assertEqual(self.client.get(reverse("home")).context["waiting_trials"], 0)

    def test_scouts_and_visitors_have_no_badge(self):
        self.make_invite()
        self.assertEqual(self.client.get(reverse("home")).context["waiting_trials"], 0)
        self.client.force_login(self.scout)
        self.assertEqual(self.client.get(reverse("home")).context["waiting_trials"], 0)


class AdminTests(TrialTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(User.objects.create_superuser("boss", password="pass12345!"))

    def test_only_the_guardian_tick_can_change(self):
        invite = self.make_invite(self.minor, status=Status.ACCEPTED)
        url = reverse("admin:trials_trialinvite_change", args=[invite.pk])
        self.assertContains(self.client.get(url), "0780000001")
        self.client.post(url, {"guardian_agreed": "on", "venue": "Elsewhere", "status": "declined"})
        invite.refresh_from_db()
        self.assertTrue(invite.guardian_agreed)
        self.assertEqual((invite.venue, invite.status), ("Amahoro Stadium", Status.ACCEPTED))

    def test_admin_cannot_add_invites(self):
        self.assertEqual(self.client.get(reverse("admin:trials_trialinvite_add")).status_code, 403)

    def test_call_filter_lists_only_trials_waiting_for_a_guardian(self):
        needed = self.make_invite(self.minor, status=Status.ACCEPTED)
        self.make_invite(self.minor)
        self.make_invite(self.minor, status=Status.ACCEPTED, guardian_agreed=True)
        self.make_invite(self.minor, status=Status.ACCEPTED, days=-1)
        self.make_invite(self.adult, status=Status.ACCEPTED)
        response = self.client.get(
            reverse("admin:trials_trialinvite_changelist"), {"guardian_call": "needed"}
        )
        self.assertEqual(list(response.context["cl"].queryset), [needed])
