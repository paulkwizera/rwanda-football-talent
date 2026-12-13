from django import forms

from players.choices import DISTRICTS, FEET, GENDERS, POSITIONS

from .models import ScoutProfile, ShortlistEntry


class ScoutProfileForm(forms.ModelForm):
    class Meta:
        model = ScoutProfile
        fields = ("organisation", "district", "about", "website")
        widgets = {"about": forms.Textarea(attrs={"rows": 4})}


class ShortlistNoteForm(forms.ModelForm):
    class Meta:
        model = ShortlistEntry
        fields = ("note",)
        labels = {"note": "Your note"}
        widgets = {
            "note": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "e.g. Fast, good first touch. Watch again in January.",
                }
            )
        }


class PlayerSearchForm(forms.Form):
    SORT_CHOICES = [
        ("", "Recently updated"),
        ("newest", "Newest players"),
        ("youngest", "Youngest first"),
        ("tallest", "Tallest first"),
    ]

    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False, label="Sort by")
    q = forms.CharField(
        required=False,
        label="Name, team or pitch",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Kimisagara"}),
    )
    position = forms.ChoiceField(choices=[("", "Any position")] + POSITIONS, required=False)
    district = forms.ChoiceField(choices=[("", "Any district")] + DISTRICTS, required=False)
    gender = forms.ChoiceField(choices=[("", "Any")] + GENDERS, required=False)
    preferred_foot = forms.ChoiceField(choices=[("", "Any foot")] + FEET, required=False)
    age_min = forms.IntegerField(required=False, min_value=8, max_value=40, label="Min age")
    age_max = forms.IntegerField(required=False, min_value=8, max_value=40, label="Max age")
    min_height = forms.IntegerField(
        required=False, min_value=100, max_value=230, label="Min height (cm)"
    )
    nationality = forms.CharField(required=False, max_length=60)
    open_to_trials = forms.BooleanField(required=False, label="Open to trials only")
    has_videos = forms.BooleanField(required=False, label="Has highlight videos")

    def clean(self):
        cleaned = super().clean()
        age_min, age_max = cleaned.get("age_min"), cleaned.get("age_max")
        if age_min is not None and age_max is not None and age_min > age_max:
            raise forms.ValidationError("Min age can't be bigger than max age.")
        return cleaned
