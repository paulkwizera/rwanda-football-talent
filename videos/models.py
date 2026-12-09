from django.db import models

from players.models import PlayerProfile

MAX_VIDEOS_PER_PLAYER = 5


class PlayerVideo(models.Model):
    """A highlight clip on YouTube that a player shows on their profile."""

    player = models.ForeignKey(PlayerProfile, on_delete=models.CASCADE, related_name="videos")
    title = models.CharField(
        max_length=80, help_text="e.g. 'Goals and assists, U17 league 2026'"
    )
    youtube_id = models.CharField(max_length=11)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.player})"

    @property
    def watch_url(self):
        return f"https://www.youtube.com/watch?v={self.youtube_id}"

    @property
    def embed_url(self):
        # The no-cookie domain doesn't track visitors until they press play.
        return f"https://www.youtube-nocookie.com/embed/{self.youtube_id}?autoplay=1&rel=0"

    @property
    def thumbnail_url(self):
        return f"https://i.ytimg.com/vi/{self.youtube_id}/hqdefault.jpg"
