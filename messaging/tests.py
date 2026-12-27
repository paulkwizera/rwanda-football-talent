from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from players.forms import PlayerProfileForm
from players.models import PlayerProfile
from scouting.models import ScoutProfile

from .models import Conversation, Message


def born(age):
    return date.today() - timedelta(days=age * 366)


def make_player(username, age=20, **extra):
    user = User.objects.create_user(username=username, password="pass12345!", role="player")
    data = {
        "date_of_birth": born(age),
        "gender": "male",
        "district": "gasabo",
        "position": "ST",
        "height_cm": 175,
        "weight_kg": 65,
        "training_pitch": "Kimisagara pitch",
        "guardian_name": "Mama Eric",
        "guardian_phone": "0780000001",
    }
    return PlayerProfile.objects.create(user=user, **{**data, **extra})


def make_scout(username, verified=True, role="scout"):
    user = User.objects.create_user(username=username, password="pass12345!", role=role)
    ScoutProfile.objects.create(
        user=user, organisation=f"{username} FC", district="gasabo", is_verified=verified
    )
    return user


class MessagingTestCase(TestCase):
    def setUp(self):
        self.scout = make_scout("scout")
        self.adult = make_player("adult")
        self.minor = make_player("minor", age=15)
        self.agreed_minor = make_player("agreed", age=15, guardian_agreed=True)

    def start(self, player, body="Hello, can I watch you train?"):
        return self.client.post(reverse("messaging:start", args=[player.pk]), {"body": body})

    def make_conversation(self, player, body="First message"):
        conversation = Conversation.objects.create(recruiter=self.scout, player=player)
        Message.objects.create(conversation=conversation, sender=self.scout, body=body)
        return conversation

    def reply(self, conversation, body="A reply"):
        return self.client.post(
            reverse("messaging:conversation", args=[conversation.pk]), {"body": body}
        )

    def open_page(self, conversation):
        return self.client.get(reverse("messaging:conversation", args=[conversation.pk]))


class StartConversationTests(MessagingTestCase):
    def test_verified_scout_can_message_an_adult(self):
        self.client.force_login(self.scout)
        response = self.start(self.adult)
        conversation = Conversation.objects.get()
        self.assertRedirects(response, reverse("messaging:conversation", args=[conversation.pk]))
        self.assertEqual(conversation.thread.get().sender, self.scout)

    def test_verified_academy_can_message(self):
        self.client.force_login(make_scout("academy", role="academy"))
        self.start(self.adult)
        self.assertEqual(Message.objects.count(), 1)

    def test_unverified_scout_cannot(self):
        self.client.force_login(make_scout("new", verified=False))
        self.assertEqual(self.start(self.adult).status_code, 403)
        self.assertFalse(Conversation.objects.exists())

    def test_players_cannot_start(self):
        self.client.force_login(self.adult.user)
        self.assertEqual(self.start(self.agreed_minor).status_code, 403)
        self.assertFalse(Conversation.objects.exists())

    def test_logged_out_goes_to_login(self):
        self.assertIn(reverse("accounts:login"), self.start(self.adult).url)

    def test_minor_needs_guardian_agreement(self):
        self.client.force_login(self.scout)
        response = self.start(self.minor)
        self.assertRedirects(response, reverse("players:detail", args=[self.minor.pk]))
        self.assertFalse(Conversation.objects.exists())

    def test_minor_with_agreement_can_be_messaged(self):
        self.client.force_login(self.scout)
        self.start(self.agreed_minor)
        self.assertEqual(Message.objects.count(), 1)

    def test_hidden_player_is_not_found(self):
        hidden = make_player("hidden", is_visible=False)
        self.client.force_login(self.scout)
        self.assertEqual(self.start(hidden).status_code, 404)

    def test_blank_message_creates_nothing(self):
        self.client.force_login(self.scout)
        self.assertEqual(self.start(self.adult, "   ").status_code, 200)
        self.assertFalse(Conversation.objects.exists())

    def test_starting_twice_keeps_one_conversation(self):
        self.client.force_login(self.scout)
        self.start(self.adult)
        self.start(self.adult, "Second")
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 2)

    def test_message_page_opens_the_existing_conversation(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.scout)
        response = self.client.get(reverse("messaging:start", args=[self.adult.pk]))
        self.assertRedirects(response, reverse("messaging:conversation", args=[conversation.pk]))


class ConversationTests(MessagingTestCase):
    def test_player_can_read_and_reply(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.adult.user)
        self.assertContains(self.open_page(conversation), "First message")
        self.reply(conversation)
        self.assertEqual(conversation.thread.last().sender, self.adult.user)

    def test_outsiders_cannot_read_or_reply(self):
        conversation = self.make_conversation(self.adult)
        for user in (make_scout("other"), self.minor.user):
            self.client.force_login(user)
            self.assertEqual(self.open_page(conversation).status_code, 404)
            self.assertEqual(self.reply(conversation).status_code, 404)
        self.assertEqual(conversation.thread.count(), 1)

    def test_message_text_is_escaped(self):
        conversation = self.make_conversation(self.adult, "<script>alert(1)</script>")
        self.client.force_login(self.adult.user)
        self.assertNotContains(self.open_page(conversation), "<script>alert(1)")

    def test_message_length_limit_counts_a_line_break_once(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.scout)
        self.reply(conversation, "a" * 998 + "\r\n" + "b")
        self.assertEqual(conversation.thread.count(), 2)
        self.reply(conversation, "a" * 1001)
        self.assertEqual(conversation.thread.count(), 2)

    def assert_read_only(self, conversation):
        for user in (conversation.recruiter, conversation.player.user):
            self.client.force_login(user)
            page = self.open_page(conversation)
            self.assertContains(page, "First message")
            self.assertNotContains(page, 'name="body"')
            self.reply(conversation)
        self.assertEqual(conversation.thread.count(), 1)

    def test_read_only_when_scout_loses_verification(self):
        conversation = self.make_conversation(self.adult)
        ScoutProfile.objects.filter(user=self.scout).update(is_verified=False)
        self.assert_read_only(conversation)

    def test_read_only_when_agreement_is_removed(self):
        conversation = self.make_conversation(self.agreed_minor)
        PlayerProfile.objects.filter(pk=self.agreed_minor.pk).update(guardian_agreed=False)
        self.assert_read_only(conversation)

    def test_read_only_when_player_hides(self):
        conversation = self.make_conversation(self.adult)
        PlayerProfile.objects.filter(pk=self.adult.pk).update(is_visible=False)
        self.assert_read_only(conversation)

    def test_read_only_when_scout_account_is_deactivated(self):
        conversation = self.make_conversation(self.adult)
        User.objects.filter(pk=self.scout.pk).update(is_active=False)
        self.client.force_login(self.adult.user)
        self.reply(conversation)
        self.assertEqual(conversation.thread.count(), 1)


class SafetyNoticeTests(MessagingTestCase):
    def test_scout_sees_guardian_contact(self):
        conversation = self.make_conversation(self.agreed_minor)
        self.client.force_login(self.scout)
        page = self.open_page(conversation)
        self.assertContains(page, "Mama Eric")
        self.assertContains(page, "0780000001")

    def test_unverified_scout_loses_guardian_contact(self):
        conversation = self.make_conversation(self.agreed_minor)
        ScoutProfile.objects.filter(user=self.scout).update(is_verified=False)
        self.client.force_login(self.scout)
        self.assertNotContains(self.open_page(conversation), "0780000001")

    def test_minor_is_told_how_to_stay_safe(self):
        conversation = self.make_conversation(self.agreed_minor)
        self.client.force_login(self.agreed_minor.user)
        self.assertContains(self.open_page(conversation), "Never meet a scout alone")

    def test_adult_conversation_has_no_guardian_details(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.scout)
        page = self.open_page(conversation)
        self.assertNotContains(page, "Mama Eric")
        self.assertContains(page, "admins can read")


class GuardianAgreementTests(MessagingTestCase):
    def save_profile(self, **changes):
        self.client.force_login(self.agreed_minor.user)
        form = PlayerProfileForm(instance=self.agreed_minor)
        data = {name: form[name].value() for name in form.fields}
        data = {k: v for k, v in data.items() if v not in (None, False) and "photo" not in k}
        response = self.client.post(reverse("players:edit_profile"), {**data, **changes})
        self.assertEqual(response.status_code, 302)
        self.agreed_minor.refresh_from_db()

    def test_player_cannot_give_the_agreement(self):
        self.assertNotIn("guardian_agreed", PlayerProfileForm().fields)
        PlayerProfile.objects.filter(pk=self.agreed_minor.pk).update(guardian_agreed=False)
        self.save_profile(guardian_agreed="on")
        self.assertFalse(self.agreed_minor.guardian_agreed)

    def test_other_edits_keep_the_agreement(self):
        self.save_profile(bio="Fast winger")
        self.assertTrue(self.agreed_minor.guardian_agreed)

    def test_new_guardian_phone_clears_the_agreement(self):
        self.save_profile(guardian_phone="0789999999")
        self.assertFalse(self.agreed_minor.guardian_agreed)

    def test_new_guardian_name_clears_the_agreement(self):
        self.save_profile(guardian_name="Someone Else")
        self.assertFalse(self.agreed_minor.guardian_agreed)

    def test_minor_cannot_become_an_adult_by_changing_date_of_birth(self):
        before = self.agreed_minor.date_of_birth
        self.save_profile(date_of_birth="2000-01-01", bio="Still saved")
        self.assertEqual(self.agreed_minor.date_of_birth, before)
        self.assertEqual(self.agreed_minor.bio, "Still saved")

    def test_date_of_birth_can_be_set_on_a_new_profile(self):
        self.assertFalse(PlayerProfileForm().fields["date_of_birth"].disabled)

    def test_player_past_the_age_limit_can_still_save(self):
        PlayerProfile.objects.filter(pk=self.agreed_minor.pk).update(date_of_birth=born(42))
        self.agreed_minor.refresh_from_db()
        self.save_profile(bio="Veteran")
        self.assertEqual(self.agreed_minor.bio, "Veteran")

    def test_admin_can_correct_date_of_birth(self):
        self.client.force_login(User.objects.create_superuser("boss", password="pass12345!"))
        url = reverse("admin:players_playerprofile_change", args=[self.minor.pk])
        self.assertContains(self.client.get(url), 'name="date_of_birth"')


class InboxAndProfileTests(MessagingTestCase):
    def test_inbox_shows_only_own_conversations_latest_first(self):
        self.make_conversation(self.adult, "older chat")
        self.make_conversation(self.agreed_minor, "newer chat")
        self.client.force_login(self.scout)
        html = self.client.get(reverse("messaging:inbox")).content.decode()
        self.assertLess(html.index("newer chat"), html.index("older chat"))

        self.client.force_login(self.adult.user)
        page = self.client.get(reverse("messaging:inbox"))
        self.assertContains(page, "older chat")
        self.assertNotContains(page, "newer chat")

    def test_message_button_follows_the_rules(self):
        def has_button(user, player):
            self.client.force_login(user)
            page = self.client.get(reverse("players:detail", args=[player.pk]))
            return reverse("messaging:start", args=[player.pk]) in page.content.decode()

        self.assertTrue(has_button(self.scout, self.adult))
        self.assertTrue(has_button(self.scout, self.agreed_minor))
        self.assertFalse(has_button(self.scout, self.minor))
        self.assertFalse(has_button(make_scout("new", verified=False), self.adult))
        self.assertFalse(has_button(self.adult.user, self.adult))


class AdminTests(MessagingTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(User.objects.create_superuser("boss", password="pass12345!"))

    def test_admin_can_read_but_not_edit(self):
        conversation = self.make_conversation(self.adult)
        url = reverse("admin:messaging_conversation_change", args=[conversation.pk])
        self.assertContains(self.client.get(url), "First message")
        self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_admin_can_record_the_agreement(self):
        url = reverse("admin:players_playerprofile_change", args=[self.minor.pk])
        self.assertContains(self.client.get(url), 'name="guardian_agreed"')


class UnreadTests(MessagingTestCase):
    def unread(self, user):
        """The number on the Messages link, as this user sees it."""
        self.client.force_login(user)
        return self.client.get(reverse("messaging:inbox")).context["unread_messages"]

    def test_new_message_is_unread_for_the_receiver_only(self):
        self.make_conversation(self.adult)
        self.assertEqual(self.unread(self.adult.user), 1)
        self.assertEqual(self.unread(self.scout), 0)
        self.assertEqual(self.unread(self.minor.user), 0)

    def test_opening_the_conversation_marks_it_read(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.adult.user)
        page = self.open_page(conversation)
        self.assertEqual(page.context["unread_messages"], 0)
        self.assertEqual(self.unread(self.adult.user), 0)

    def test_sender_opening_it_does_not_mark_it_read(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.scout)
        self.open_page(conversation)
        self.assertEqual(self.unread(self.adult.user), 1)

    def test_outsider_and_admin_do_not_mark_it_read(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(make_scout("other"))
        self.open_page(conversation)
        self.client.force_login(User.objects.create_superuser("boss", password="pass12345!"))
        self.client.get(reverse("admin:messaging_conversation_change", args=[conversation.pk]))
        self.assertEqual(self.unread(self.adult.user), 1)

    def test_reply_is_unread_for_the_scout(self):
        conversation = self.make_conversation(self.adult)
        self.client.force_login(self.adult.user)
        self.reply(conversation)
        self.assertEqual(self.unread(self.scout), 1)

    def test_inbox_counts_each_conversation(self):
        busy = self.make_conversation(self.adult)
        Message.objects.create(conversation=busy, sender=self.adult.user, body="One")
        Message.objects.create(conversation=busy, sender=self.adult.user, body="Two")
        quiet = self.make_conversation(self.agreed_minor)
        self.client.force_login(self.scout)
        page = self.client.get(reverse("messaging:inbox"))
        counts = {chat.pk: chat.unread for chat in page.context["page"]}
        self.assertEqual(counts, {busy.pk: 2, quiet.pk: 0})
        self.assertContains(page, "2 new")

    def test_badge_shows_on_other_pages(self):
        self.make_conversation(self.adult)
        self.client.force_login(self.adult.user)
        page = self.client.get(reverse("players:my_profile"))
        self.assertContains(page, 'class="nav-count"')
        self.client.force_login(self.scout)
        page = self.client.get(reverse("scouting:shortlist"))
        self.assertNotContains(page, 'class="nav-count"')

    def test_logged_out_pages_still_work(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
