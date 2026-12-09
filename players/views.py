from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import player_required
from videos.forms import PlayerVideoForm
from videos.models import MAX_VIDEOS_PER_PLAYER

from .forms import PlayerProfileForm
from .models import PlayerProfile


@player_required
def my_profile(request):
    profile = PlayerProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.info(request, "Add your details so scouts can find you.")
        return redirect("players:edit_profile")
    videos = list(profile.videos.all())
    return render(
        request,
        "players/profile_detail.html",
        {
            "player": profile,
            "is_owner": True,
            "can_see_contact": True,
            "videos": videos,
            "video_form": PlayerVideoForm(player=profile),
            "can_add_video": len(videos) < MAX_VIDEOS_PER_PLAYER,
            "max_videos": MAX_VIDEOS_PER_PLAYER,
        },
    )


@player_required
def edit_profile(request):
    profile = PlayerProfile.objects.filter(user=request.user).first()
    form = PlayerProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        profile = form.save(commit=False)
        profile.user = request.user
        profile.save()
        messages.success(request, "Your profile has been saved.")
        return redirect("players:my_profile")
    return render(request, "players/profile_form.html", {"form": form})


@login_required
def player_detail(request, pk):
    player = get_object_or_404(PlayerProfile.objects.select_related("user"), pk=pk)
    is_owner = player.user_id == request.user.id
    if not is_owner and not (request.user.is_recruiter and player.is_visible):
        raise Http404
    context = {
        "player": player,
        "is_owner": is_owner,
        "can_see_contact": is_owner or request.user.is_verified_recruiter,
        "videos": list(player.videos.all()),
    }
    return render(request, "players/profile_detail.html", context)
