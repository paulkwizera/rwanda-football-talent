from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.decorators import player_required
from messaging.views import conversations_for
from trials.models import TrialInvite

from .forms import ReportForm
from .models import AccountReport


@player_required
def report_conversation(request, pk):
    chat = get_object_or_404(conversations_for(request.user), pk=pk)
    back_url = reverse("messaging:conversation", args=[chat.pk])
    return report(request, chat.recruiter, back_url, conversation=chat)


@player_required
def report_trial(request, pk):
    trial = get_object_or_404(TrialInvite.objects.for_user(request.user), pk=pk)
    return report(request, trial.recruiter, reverse("trials:list"), trial=trial)


def report(request, reported, back_url, **source):
    form = ReportForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        # A double tap finds the first report instead of saving it twice.
        AccountReport.objects.get_or_create(
            reporter=request.user,
            reported=reported,
            is_handled=False,
            **source,
            **form.cleaned_data,
        )
        messages.success(
            request, "Thank you. An admin will look into it. We won't tell them you reported them."
        )
        return redirect(back_url)
    return render(
        request,
        "reports/report.html",
        {"form": form, "reported": reported, "back_url": back_url},
    )
