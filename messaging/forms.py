from django import forms

from .models import Message


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ("body",)
        labels = {"body": "Your message"}
        widgets = {"body": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, data=None, *args, **kwargs):
        # Browsers send line breaks as two characters but count them as one, so
        # normalise them before the length check.
        if data is not None:
            data = {"body": data.get("body", "").replace("\r\n", "\n")}
        super().__init__(data, *args, **kwargs)
