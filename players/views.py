from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import player_required
from scouting.forms import ShortlistNoteForm
from scouting.models import ProfileView, ShortlistEntry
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
def player_dashboard(request):
    """The player's home screen: how complete their profile is and what to do next."""
    profile = PlayerProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.info(request, "Add your details so scouts can find you.")
        return redirect("players:edit_profile")

    video_count = profile.videos.count()
    week_ago = timezone.now() - timedelta(days=7)
    checklist = [
        ("Profile picture", bool(profile.photo)),
        ("Cover picture", bool(profile.cover_photo)),
        ("About me", bool(profile.bio)),
        ("Training days", bool(profile.training_days)),
        ("Current team", bool(profile.current_team)),
        ("At least one highlight video", video_count > 0),
    ]
    done = sum(1 for _, ok in checklist if ok)
    return render(
        request,
        "players/dashboard.html",
        {
            "player": profile,
            "checklist": checklist,
            "completeness": round(100 * done / len(checklist)),
            "video_count": video_count,
            "views_this_week": profile.profile_views.filter(last_viewed_at__gte=week_ago).count(),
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
    if request.user.is_recruiter and not is_owner:
        ProfileView.objects.update_or_create(
            recruiter=request.user, player=player, defaults={"last_viewed_at": timezone.now()}
        )
    can_shortlist = request.user.is_recruiter
    saved_entry = None
    if can_shortlist:
        saved_entry = ShortlistEntry.objects.filter(recruiter=request.user, player=player).first()
    context = {
        "player": player,
        "is_owner": is_owner,
        "can_shortlist": can_shortlist,
        "is_saved": saved_entry is not None,
        "saved_entry": saved_entry,
        "note_form": ShortlistNoteForm(instance=saved_entry) if saved_entry else None,
        "can_see_contact": is_owner or request.user.is_verified_recruiter,
        "can_message": (
            not is_owner and request.user.is_verified_recruiter and player.can_be_messaged
        ),
        "can_invite": (
            not is_owner and request.user.is_verified_recruiter and player.can_be_invited
        ),
        "videos": list(player.videos.all()),
    }
    return render(request, "players/profile_detail.html", context)
