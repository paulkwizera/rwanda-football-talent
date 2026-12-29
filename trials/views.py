from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import player_required, recruiter_required
from players.models import PlayerProfile

from .forms import TrialInviteForm
from .models import TrialInvite

Status = TrialInvite.Status


@login_required
def invite_list(request):
    invites = TrialInvite.objects.for_user(request.user)
    active = list(invites.active().order_by("starts_at", "pk"))
    closed = invites.exclude(pk__in=[invite.pk for invite in active])
    return render(
        request,
        "trials/list.html",
        {
            "active": active,
            "page": Paginator(closed, 20).get_page(request.GET.get("page")),
            "is_recruiter": request.user.is_recruiter,
            "can_see_guardian": request.user.is_verified_recruiter,
        },
    )


@recruiter_required
def invite(request, player_pk):
    if not request.user.is_verified_recruiter:
        raise PermissionDenied
    player = get_object_or_404(
        PlayerProfile.objects.select_related("user"), pk=player_pk, is_visible=True
    )
    if not player.can_be_invited:
        messages.error(request, f"{player.user} can't be invited to trials right now.")
        return redirect("players:detail", pk=player.pk)

    form = TrialInviteForm(request.POST if request.method == "POST" else None)
    is_valid = request.method == "POST" and form.is_valid()
    with transaction.atomic():
        if is_valid:
            # Lock the player, so a double tap can't send two invites.
            PlayerProfile.objects.select_for_update().get(pk=player.pk)
        already_waiting = (
            TrialInvite.objects.upcoming()
            .filter(recruiter=request.user, player=player, status=Status.PENDING)
            .exists()
        )
        if is_valid and not already_waiting:
            form.instance.recruiter = request.user
            form.instance.player = player
            form.save()
    if already_waiting:
        messages.info(
            request,
            f"{player.user} hasn't answered your last invite yet. To change it, cancel it and send a new one.",
        )
        return redirect("trials:list")
    if is_valid:
        messages.success(request, f"Invite sent to {player.user}.")
        return redirect("trials:list")
    return render(
        request,
        "trials/invite.html",
        {"player": player, "form": form, "is_recruiter": True, "show_guardian": True},
    )


def change_status(invite, new_status, *allowed):
    """Change the status only if it is still one of the allowed ones, so an
    accept and a cancel at the same moment can't overwrite each other."""
    return bool(
        TrialInvite.objects.upcoming()
        .filter(pk=invite.pk, status__in=allowed)
        .update(status=new_status)
    )


@player_required
@require_POST
def accept(request, pk):
    trial = get_object_or_404(TrialInvite.objects.for_user(request.user), pk=pk)
    if trial.can_accept and change_status(trial, Status.ACCEPTED, Status.PENDING):
        if trial.player.is_minor:
            messages.success(
                request,
                "You accepted. The trial is confirmed once we call your parent or guardian and they agree.",
            )
        else:
            messages.success(request, "You accepted. The trial is confirmed.")
    else:
        messages.error(request, "This invite can't be accepted any more.")
    return redirect("trials:list")


@player_required
@require_POST
def decline(request, pk):
    trial = get_object_or_404(TrialInvite.objects.for_user(request.user), pk=pk)
    if change_status(trial, Status.DECLINED, Status.PENDING, Status.ACCEPTED):
        messages.success(request, "You declined the trial.")
    else:
        messages.error(request, "This invite can't be declined any more.")
    return redirect("trials:list")


@recruiter_required
@require_POST
def cancel(request, pk):
    trial = get_object_or_404(TrialInvite.objects.for_user(request.user), pk=pk)
    if change_status(trial, Status.CANCELLED, Status.PENDING, Status.ACCEPTED):
        messages.success(request, "The trial is cancelled. The player will see this on their Trials page.")
    else:
        messages.error(request, "This invite can't be cancelled any more.")
    return redirect("trials:list")
