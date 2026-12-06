from datetime import date
from pathlib import PurePath
from uuid import uuid4

from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile
from PIL import Image

from .images import AVATAR_SIZE, COVER_SIZE, MAX_UPLOAD_MB, shrink_image
from .models import PlayerProfile

IMAGE_FIELDS = {
    # field name: (max size, crop to square?)
    "photo": (AVATAR_SIZE, True),
    "cover_photo": (COVER_SIZE, False),
}


def calculate_age(dob, today=None):
    today = today or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class PlayerProfileForm(forms.ModelForm):
    remove_photo = forms.BooleanField(required=False, label="Remove profile picture")
    remove_cover_photo = forms.BooleanField(required=False, label="Remove cover picture")

    # Groups of fields shown as separate cards on the form page.
    SECTIONS = [
        ("About you", "", ["date_of_birth", "gender", "nationality", "district", "bio"]),
        ("Football", "Your position and body measurements.",
         ["position", "secondary_position", "preferred_foot", "height_cm", "weight_kg", "current_team"]),
        ("Where scouts can watch you", "Scouts use this to come and see you train.",
         ["training_pitch", "training_days"]),
        ("Parent or guardian", "Required if you are under 18. Scouts contact them, not you.",
         ["guardian_name", "guardian_phone"]),
        ("Visibility", "", ["open_to_trials", "is_visible"]),
    ]

    class Meta:
        model = PlayerProfile
        exclude = ("user", "created_at", "updated_at")
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "bio": forms.Textarea(attrs={"rows": 4, "placeholder": "Tell scouts about your game, your strengths and your goals."}),
            "photo": forms.FileInput(attrs={"accept": "image/*", "data-preview": "photo-preview"}),
            "cover_photo": forms.FileInput(attrs={"accept": "image/*", "data-preview": "cover-preview"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remember the current files so replaced ones can be deleted.
        self._old_files = {name: getattr(self.instance, name).name for name in IMAGE_FIELDS}
        # URLs of the saved pictures, for the previews. (Read now, because after a
        # failed submit the instance may hold a new, not-yet-saved upload.)
        self.current_images = {
            name: getattr(self.instance, name).url if getattr(self.instance, name) else ""
            for name in IMAGE_FIELDS
        }

    def sections(self):
        for title, hint, names in self.SECTIONS:
            yield title, hint, [self[name] for name in names]

    # --- pictures -------------------------------------------------------

    def _clean_image(self, name):
        upload = self.cleaned_data.get(name)
        if not isinstance(upload, UploadedFile):
            return upload  # nothing new uploaded
        if upload.size > MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(f"Please choose a picture smaller than {MAX_UPLOAD_MB} MB.")
        max_size, square = IMAGE_FIELDS[name]
        try:
            upload.seek(0)
            data = shrink_image(upload, max_size, square=square)
        except (OSError, ValueError, Image.DecompressionBombError):
            raise forms.ValidationError("We couldn't read that picture. Try a JPG or PNG.")
        # A random file name, so names in the original file name aren't exposed.
        return SimpleUploadedFile(f"{uuid4().hex[:16]}.jpg", data, content_type="image/jpeg")

    def clean_photo(self):
        return self._clean_image("photo")

    def clean_cover_photo(self):
        return self._clean_image("cover_photo")

    # --- other rules ----------------------------------------------------

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]
        if dob >= date.today():
            raise forms.ValidationError("Date of birth must be in the past.")
        age = calculate_age(dob)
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

    def save(self, commit=True):
        profile = super().save(commit=False)
        for name in IMAGE_FIELDS:
            new_upload = isinstance(self.cleaned_data.get(name), UploadedFile)
            if self.cleaned_data.get(f"remove_{name}") and not new_upload:
                setattr(profile, name, "")
            old_name = self._old_files[name]
            if old_name and (new_upload or not getattr(profile, name)):
                profile._meta.get_field(name).storage.delete(old_name)
        if commit:
            profile.save()
        return profile
