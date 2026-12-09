from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from players.models import PlayerProfile
from scouting.filters import filter_players
from scouting.models import ScoutProfile

from .forms import PlayerVideoForm
from .models import MAX_VIDEOS_PER_PLAYER, PlayerVideo
from .youtube import youtube_id

VIDEO = "dQw4w9WgXcQ"


def make_player(username="p1"):
    user = User.objects.create_user(username=username, password="pass12345!", role="player")
    return PlayerProfile.objects.create(
        user=user,
        date_of_birth=date(2004, 1, 1),
        gender="male",
        district="gasabo",
        position="ST",
        height_cm=175,
        weight_kg=65,
        training_pitch="Kimisagara pitch",
    )


def add_video(player, n):
    return PlayerVideo.objects.create(player=player, title=f"Clip {n}", youtube_id=f"{n:011d}")


class YoutubeIdTests(TestCase):
    def test_accepts_common_link_shapes(self):
        links = [
            f"https://www.youtube.com/watch?v={VIDEO}",
            f"https://m.youtube.com/watch?v={VIDEO}&t=42s",
            f"https://youtu.be/{VIDEO}?si=abc123",
            f"https://www.youtube.com/shorts/{VIDEO}",
            f"https://www.youtube.com/embed/{VIDEO}",
            f"youtube.com/watch?v={VIDEO}",
            f"  https://youtu.be/{VIDEO}  ",
        ]
        for link in links:
            with self.subTest(link=link):
                self.assertEqual(youtube_id(link), VIDEO)

    def test_rejects_other_links(self):
        links = [
            "",
            "https://vimeo.com/12345",
            f"https://evil.com/watch?v={VIDEO}",
            f"https://youtube.com.evil.com/watch?v={VIDEO}",
            "https://www.youtube.com/watch?v=tooShort",
            "https://www.youtube.com/@somechannel",
            f"javascript:alert('{VIDEO}')",
        ]
        for link in links:
            with self.subTest(link=link):
                self.assertIsNone(youtube_id(link))


class PlayerVideoFormTests(TestCase):
    def setUp(self):
        self.player = make_player()

    def form(self, url=f"https://youtu.be/{VIDEO}", title="My goals"):
        return PlayerVideoForm(data={"title": title, "url": url}, player=self.player)

    def test_saves_the_video_id(self):
        form = self.form()
        self.assertTrue(form.is_valid(), form.errors)
        video = form.save()
        self.assertEqual(video.youtube_id, VIDEO)
        self.assertEqual(video.player, self.player)

    def test_rejects_non_youtube_link(self):
        form = self.form(url="https://example.com/video.mp4")
        self.assertFalse(form.is_valid())
        self.assertIn("url", form.errors)

    def test_rejects_the_same_video_twice(self):
        self.form().save()
        self.assertFalse(self.form().is_valid())

    def test_limit_of_five_videos(self):
        for n in range(MAX_VIDEOS_PER_PLAYER):
            add_video(self.player, n)
        form = self.form()
        self.assertFalse(form.is_valid())
        self.assertTrue(form.non_field_errors())


class VideoViewTests(TestCase):
    def setUp(self):
        self.player = make_player()
        self.client.force_login(self.player.user)

    def test_player_adds_video(self):
        response = self.client.post(
            reverse("videos:add"), {"title": "Skills", "url": f"https://youtu.be/{VIDEO}"}
        )
        self.assertRedirects(response, reverse("players:my_profile"))
        self.assertEqual(self.player.videos.get().youtube_id, VIDEO)

    def test_player_deletes_own_video(self):
        video = add_video(self.player, 1)
        self.client.post(reverse("videos:delete", args=[video.pk]))
        self.assertFalse(PlayerVideo.objects.exists())

    def test_cannot_delete_someone_elses_video(self):
        other = add_video(make_player("p2"), 1)
        response = self.client.post(reverse("videos:delete", args=[other.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(PlayerVideo.objects.filter(pk=other.pk).exists())

    def test_delete_needs_post(self):
        video = add_video(self.player, 1)
        response = self.client.get(reverse("videos:delete", args=[video.pk]))
        self.assertEqual(response.status_code, 405)

    def test_scouts_cannot_add_videos(self):
        scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        self.client.force_login(scout)
        response = self.client.post(
            reverse("videos:add"), {"title": "x", "url": f"https://youtu.be/{VIDEO}"}
        )
        self.assertEqual(response.status_code, 403)

    def test_videos_show_on_profile(self):
        add_video(self.player, 7)
        response = self.client.get(reverse("players:my_profile"))
        self.assertContains(response, "Clip 7")
        self.assertContains(response, "youtube-nocookie.com/embed/00000000007")


class HasVideosFilterTests(TestCase):
    def test_filter_and_card_count(self):
        with_video = make_player("with")
        make_player("without")
        add_video(with_video, 1)
        add_video(with_video, 2)

        result = filter_players(PlayerProfile.objects.all(), {"has_videos": True})
        self.assertEqual(list(result), [with_video])

        scout = User.objects.create_user(username="scout", password="pass12345!", role="scout")
        ScoutProfile.objects.create(user=scout, organisation="APR Academy", district="gasabo")
        self.client.force_login(scout)
        response = self.client.get(reverse("scouting:search"), {"has_videos": "on"})
        players = list(response.context["page"])
        self.assertEqual(players, [with_video])
        self.assertEqual(players[0].video_count, 2)
