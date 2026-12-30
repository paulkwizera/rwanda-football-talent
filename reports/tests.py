from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from messaging.models import Conversation
from messaging.tests import make_player, make_scout
from trials.models import TrialInvite

from .models import AccountReport

Reason = AccountReport.Reason


class ReportTestCase(TestCase):
    def setUp(self):
        self.scout = make_scout("scout")
        self.player = make_player("minor", age=15, guardian_agreed=True)
        self.chat = Conversation.objects.create(recruiter=self.scout, player=self.player)
        self.trial = TrialInvite.objects.create(
            recruiter=self.scout,
            player=self.player,
            starts_at=timezone.now() + timedelta(days=3),
            venue="Amahoro Stadium",
        )
        self.chat_url = reverse("reports:conversation", args=[self.chat.pk])
        self.trial_url = reverse("reports:trial", args=[self.trial.pk])

    def report(self, url, reason=Reason.MONEY, note=""):
        return self.client.post(url, {"reason": reason, "note": note})


class SendReportTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.player.user)

    def test_report_from_a_conversation(self):
        response = self.report(self.chat_url, note="He asked for 20,000 RWF")
        self.assertRedirects(response, reverse("messaging:conversation", args=[self.chat.pk]))
        report = AccountReport.objects.get()
        self.assertEqual((report.reporter, report.reported), (self.player.user, self.scout))
        self.assertEqual((report.conversation, report.trial), (self.chat, None))
        self.assertEqual((report.reason, report.note), (Reason.MONEY, "He asked for 20,000 RWF"))
        self.assertFalse(report.is_handled)

    def test_report_from_a_trial(self):
        self.assertRedirects(self.report(self.trial_url), reverse("trials:list"))
        report = AccountReport.objects.get()
        self.assertEqual((report.reported, report.trial), (self.scout, self.trial))
        self.assertIsNone(report.conversation)

    def test_can_report_after_the_scout_loses_verification(self):
        self.scout.scout_profile.is_verified = False
        self.scout.scout_profile.save()
        self.report(self.chat_url)
        self.assertEqual(AccountReport.objects.count(), 1)

    def test_a_reason_is_required(self):
        self.assertEqual(self.report(self.chat_url, reason="").status_code, 200)
        self.assertFalse(AccountReport.objects.exists())

    def test_other_needs_a_note(self):
        response = self.report(self.chat_url, reason=Reason.OTHER, note="  ")
        self.assertContains(response, "Tell us what happened")
        self.assertFalse(AccountReport.objects.exists())

    def test_double_tap_saves_one_report(self):
        self.report(self.chat_url)
        self.report(self.chat_url)
        self.assertEqual(AccountReport.objects.count(), 1)

    def test_can_send_new_information(self):
        self.report(self.chat_url)
        self.report(self.chat_url, note="Now he wants to meet alone")
        self.assertEqual(AccountReport.objects.count(), 2)

    def test_same_problem_again_after_the_first_was_handled(self):
        self.report(self.chat_url)
        AccountReport.objects.update(is_handled=True)
        self.report(self.chat_url)
        self.assertEqual(AccountReport.objects.count(), 2)

    def test_reporting_changes_nothing_for_the_scout(self):
        self.report(self.chat_url)
        self.scout.refresh_from_db()
        self.assertTrue(self.scout.is_active)
        self.assertTrue(self.scout.is_verified_recruiter)


class AccessTests(ReportTestCase):
    def test_other_players_cannot_use_someone_elses_chat_or_trial(self):
        self.client.force_login(make_player("other").user)
        for url in (self.chat_url, self.trial_url):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.report(url).status_code, 404)
        self.assertFalse(AccountReport.objects.exists())

    def test_scouts_cannot_report(self):
        self.client.force_login(self.scout)
        for url in (self.chat_url, self.trial_url):
            self.assertEqual(self.report(url).status_code, 403)
        self.assertFalse(AccountReport.objects.exists())

    def test_logged_out_goes_to_login(self):
        self.assertIn(reverse("accounts:login"), self.report(self.chat_url).url)

    def test_only_the_player_sees_the_links(self):
        pages = (
            (reverse("messaging:conversation", args=[self.chat.pk]), self.chat_url),
            (reverse("trials:list"), self.trial_url),
        )
        for page, link in pages:
            self.client.force_login(self.player.user)
            self.assertContains(self.client.get(page), link)
            self.client.force_login(self.scout)
            self.assertNotContains(self.client.get(page), link)

    def test_past_trials_can_still_be_reported(self):
        TrialInvite.objects.update(starts_at=timezone.now() - timedelta(days=1))
        self.client.force_login(self.player.user)
        self.assertContains(self.client.get(reverse("trials:list")), self.trial_url)


class AdminTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.report_obj = AccountReport.objects.create(
            reporter=self.player.user, reported=self.scout,
            conversation=self.chat, reason=Reason.MONEY, note="Asked for money",
        )
        self.url = reverse("admin:reports_accountreport_change", args=[self.report_obj.pk])
        self.client.force_login(User.objects.create_superuser("boss", password="x"))

    def test_page_links_to_the_evidence_and_the_verification_tick(self):
        response = self.client.get(self.url)
        self.assertContains(
            response, reverse("admin:messaging_conversation_change", args=[self.chat.pk])
        )
        self.assertContains(
            response,
            reverse("admin:scouting_scoutprofile_change", args=[self.scout.scout_profile.pk]),
        )

    def test_admin_can_only_change_the_outcome(self):
        self.client.post(
            self.url, {"is_handled": "on", "admin_note": "Called the scout", "note": "changed"}
        )
        self.report_obj.refresh_from_db()
        self.assertTrue(self.report_obj.is_handled)
        self.assertEqual(self.report_obj.admin_note, "Called the scout")
        self.assertEqual(self.report_obj.note, "Asked for money")

    def test_list_puts_open_reports_first(self):
        self.report_obj.is_handled = True
        self.report_obj.save()
        still_open = AccountReport.objects.create(
            reporter=self.player.user, reported=self.scout, reason=Reason.ALONE
        )
        # Older than the handled one, but still first.
        AccountReport.objects.filter(pk=still_open.pk).update(
            created_at=timezone.now() - timedelta(days=9)
        )
        response = self.client.get(reverse("admin:reports_accountreport_changelist"))
        self.assertEqual(list(response.context["cl"].result_list), [still_open, self.report_obj])

    def test_report_survives_when_the_player_is_deleted(self):
        self.player.user.delete()
        self.report_obj.refresh_from_db()
        self.assertIsNone(self.report_obj.reporter)
        self.assertEqual(self.client.get(self.url).status_code, 200)


class TopBarTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.list_url = reverse("admin:reports_accountreport_changelist")
        for handled in (False, False, True):
            AccountReport.objects.create(
                reporter=self.player.user, reported=self.scout,
                reason=Reason.MONEY, is_handled=handled,
            )

    def home(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("home"))

    def test_admin_sees_how_many_reports_are_open(self):
        response = self.home(User.objects.create_superuser("boss", password="x"))
        self.assertContains(response, self.list_url)
        self.assertContains(response, '2<span class="sr-only"> to review</span>')

    def test_no_number_when_everything_is_handled(self):
        AccountReport.objects.update(is_handled=True)
        response = self.home(User.objects.create_superuser("boss", password="x"))
        self.assertContains(response, self.list_url)
        self.assertNotContains(response, "to review</span>")

    def test_hidden_from_everyone_who_cannot_open_the_list(self):
        helper = User.objects.create_user("helper", password="x", is_staff=True)
        for user in (self.player.user, self.scout, helper):
            self.assertNotContains(self.home(user), self.list_url)
