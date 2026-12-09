from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from accounts.decorators import player_required
from players.models import PlayerProfile

from .forms import PlayerVideoForm
from .models import PlayerVideo


@require_POST
@player_required
def add_video(request):
    player = PlayerProfile.objects.filter(user=request.user).first()
    if player is None:
        messages.info(request, "Add your details first, then you can add videos.")
        return redirect("players:edit_profile")

    form = PlayerVideoForm(request.POST, player=player)
    if form.is_valid():
        form.save()
        messages.success(request, "Video added. Scouts can watch it on your profile.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("players:my_profile")


@require_POST
@player_required
def delete_video(request, pk):
    # Players can only delete their own videos: anyone else gets a 404.
    video = get_object_or_404(PlayerVideo, pk=pk, player__user=request.user)
    video.delete()
    messages.success(request, "Video removed.")
    return redirect("players:my_profile")
