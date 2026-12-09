from django import forms

from .models import MAX_VIDEOS_PER_PLAYER, PlayerVideo
from .youtube import youtube_id


class PlayerVideoForm(forms.ModelForm):
    url = forms.CharField(
        label="YouTube link",
        max_length=300,
        widget=forms.URLInput(attrs={"placeholder": "https://youtu.be/..."}),
        help_text="Upload your clip to YouTube first (it can be 'Unlisted'), then paste the link here.",
    )

    class Meta:
        model = PlayerVideo
        fields = ("title", "url")

    def __init__(self, *args, player=None, **kwargs):
        self.player = player
        super().__init__(*args, **kwargs)

    def clean_url(self):
        video_id = youtube_id(self.cleaned_data["url"])
        if video_id is None:
            raise forms.ValidationError(
                "That isn't a YouTube video link. Open the video on YouTube, tap Share, "
                "then Copy link and paste it here."
            )
        if self.player and self.player.videos.filter(youtube_id=video_id).exists():
            raise forms.ValidationError("This video is already on your profile.")
        return video_id

    def clean(self):
        cleaned = super().clean()
        if self.player and self.player.videos.count() >= MAX_VIDEOS_PER_PLAYER:
            raise forms.ValidationError(
                f"You can show up to {MAX_VIDEOS_PER_PLAYER} videos. "
                "Delete one before adding another."
            )
        return cleaned

    def save(self, commit=True):
        video = super().save(commit=False)
        video.player = self.player
        video.youtube_id = self.cleaned_data["url"]
        if commit:
            video.save()
        return video
