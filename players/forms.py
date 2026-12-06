from datetime import date

from django import forms

from .models import PlayerProfile


def calculate_age(dob, today=None):
    today = today or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class PlayerProfileForm(forms.ModelForm):
    class Meta:
        model = PlayerProfile
        exclude = ("user", "created_at", "updated_at")
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "bio": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]
        age = calculate_age(dob)
        if dob >= date.today():
            raise forms.ValidationError("Date of birth must be in the past.")
        if age < 8 or age > 40:
            raise forms.ValidationError("Players must be between 8 and 40 years old.")
        return dob

    def clean(self):
        cleaned = super().clean()
        dob = cleaned.get("date_of_birth")
        if dob and calculate_age(dob) < 18:
            if not cleaned.get("guardian_name"):
                self.add_error("guardian_name", "Players under 18 need a parent or guardian.")
            if not cleaned.get("guardian_phone"):
                self.add_error("guardian_phone", "Please add your parent or guardian's phone.")
        return cleaned
