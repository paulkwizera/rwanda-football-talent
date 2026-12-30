from django import forms

from .models import AccountReport


class ReportForm(forms.ModelForm):
    class Meta:
        model = AccountReport
        fields = ("reason", "note")
        widgets = {"note": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, data=None, *args, **kwargs):
        # Browsers send line breaks as two characters but count them as one, so
        # normalise them before the length check.
        if data is not None:
            data = data.copy()
            data["note"] = data.get("note", "").replace("\r\n", "\n")
        super().__init__(data, *args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        if (
            cleaned.get("reason") == AccountReport.Reason.OTHER
            and "note" not in self.errors
            and not cleaned.get("note")
        ):
            self.add_error("note", "Tell us what happened, so we know what to look for.")
        return cleaned
