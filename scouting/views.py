from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import redirect, render

from accounts.decorators import recruiter_required
from players.models import PlayerProfile

from .filters import filter_players
from .forms import PlayerSearchForm, ScoutProfileForm
from .models import ScoutProfile


@recruiter_required
def edit_profile(request):
    profile = ScoutProfile.objects.filter(user=request.user).first()
    form = ScoutProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        profile = form.save(commit=False)
        profile.user = request.user
        profile.save()
        messages.success(request, "Profile saved.")
        return redirect("scouting:search")
    return render(request, "scouting/profile_form.html", {"form": form})


@recruiter_required
def search(request):
    if not ScoutProfile.objects.filter(user=request.user).exists():
        messages.info(request, "Tell players who you are before you start searching.")
        return redirect("scouting:edit_profile")

    form = PlayerSearchForm(request.GET or None)
    players = (
        PlayerProfile.objects.filter(is_visible=True)
        .select_related("user")
        .annotate(video_count=Count("videos"))
        .order_by("-updated_at")  # annotate() drops the model's default ordering
    )
    if form.is_bound and form.is_valid():
        players = filter_players(players, form.cleaned_data)

    page = Paginator(players, 20).get_page(request.GET.get("page"))

    # Keep the filters when moving between result pages.
    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "scouting/search.html",
        {
            "form": form,
            "page": page,
            "total": page.paginator.count,
            "querystring": params.urlencode(),
        },
    )
