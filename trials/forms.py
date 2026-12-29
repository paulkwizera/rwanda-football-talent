from django import forms
from django.utils import timezone

from .models import TrialInvite


class TrialInviteForm(forms.ModelForm):
    class Meta:
        model = TrialInvite
        fields = ("starts_at", "venue", "note")
        widgets = {
            "starts_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "note": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, data=None, *args, **kwargs):
        # Browsers send line breaks as two characters but count them as one, so
        # normalise them before the length check.
        if data is not None:
            data = data.copy()
            data["note"] = data.get("note", "").replace("\r\n", "\n")
        super().__init__(data, *args, **kwargs)

    def clean_starts_at(self):
        starts_at = self.cleaned_data["starts_at"]
        if starts_at <= timezone.now():
            raise forms.ValidationError("Choose a date and time in the future.")
        return starts_at
