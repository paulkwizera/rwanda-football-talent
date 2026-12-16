from django.contrib import messages
from django.core.paginator import Paginator
from datetime import timedelta
from urllib.parse import urlencode

from django.db.models import Count, Exists, F, OuterRef
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import recruiter_required, role_required
from accounts.models import User
from players.choices import POSITIONS
from players.models import PlayerProfile

from .filters import filter_players, sort_players
from .forms import PlayerSearchForm, ScoutProfileForm, ShortlistNoteForm
from .models import ScoutProfile, ShortlistEntry


@recruiter_required
def edit_profile(request):
    profile = ScoutProfile.objects.filter(user=request.user).first()
    form = ScoutProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        profile = form.save(commit=False)
        profile.user = request.user
        profile.save()
        messages.success(request, "Profile saved.")
        return redirect("accounts:dashboard")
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
        .annotate(
            video_count=Count("videos"),
            is_saved=Exists(
                ShortlistEntry.objects.filter(recruiter=request.user, player=OuterRef("pk"))
            ),
        )
    )
    sort = ""
    if form.is_bound and form.is_valid():
        players = filter_players(players, form.cleaned_data)
        sort = form.cleaned_data["sort"]
    players = sort_players(players, sort)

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
            # How many filters are in use (sort order doesn't count), for the
            # "Filters" heading on phones where the panel starts closed.
            "active_filters": sum(
                1 for key, values in params.lists() if key != "sort" and any(values)
            ),
        },
    )


@recruiter_required
def shortlist(request):
    """Players this scout or academy has saved, most recently saved first."""
    # Players who hide their profile also drop out of shortlists.
    players = (
        PlayerProfile.objects.filter(is_visible=True, shortlist_entries__recruiter=request.user)
        .select_related("user")
        .annotate(video_count=Count("videos"), note=F("shortlist_entries__note"))
        .order_by("-shortlist_entries__created_at", "-shortlist_entries__pk")
    )
    page = Paginator(players, 20).get_page(request.GET.get("page"))
    return render(
        request, "scouting/shortlist.html", {"page": page, "total": page.paginator.count}
    )


@require_POST
@recruiter_required
def shortlist_add(request, player_pk):
    player = get_object_or_404(PlayerProfile, pk=player_pk, is_visible=True)
    ShortlistEntry.objects.get_or_create(recruiter=request.user, player=player)
    messages.success(request, f"{player.user} is on your shortlist.")
    return redirect("players:detail", pk=player.pk)


@require_POST
@recruiter_required
def shortlist_remove(request, player_pk):
    # Only touches this account's own shortlist. Removing twice is harmless.
    ShortlistEntry.objects.filter(recruiter=request.user, player_id=player_pk).delete()
    messages.success(request, "Player removed from your shortlist.")
    if request.POST.get("next") == "profile":
        return redirect("players:detail", pk=player_pk)
    return redirect("scouting:shortlist")


@require_POST
@recruiter_required
def shortlist_note(request, player_pk):
    """Save the private note on a shortlisted player. An empty note clears it."""
    entry = get_object_or_404(
        ShortlistEntry, recruiter=request.user, player_id=player_pk, player__is_visible=True
    )
    # Browsers send line breaks as two characters but count them as one, so
    # normalise them before the length check.
    note = request.POST.get("note", "").replace("\r\n", "\n")
    form = ShortlistNoteForm({"note": note}, instance=entry)
    if form.is_valid():
        form.save()
        messages.success(request, "Note saved." if form.cleaned_data["note"] else "Note cleared.")
    else:
        for error in form.errors["note"]:
            messages.error(request, error)
    return redirect("players:detail", pk=player_pk)


# Age groups academies recruit for: (label, min age, max age).
AGE_GROUPS = [
    ("Under 13", 8, 12),
    ("Under 15", 13, 14),
    ("Under 17", 15, 16),
    ("Under 20", 17, 19),
    ("20 and over", 20, 40),
]


def visible_players():
    return (
        PlayerProfile.objects.filter(is_visible=True)
        .select_related("user")
        .annotate(video_count=Count("videos"))
        .order_by("-created_at")
    )


def search_url(**filters):
    return f"{reverse('scouting:search')}?{urlencode(filters)}"


@role_required(User.Role.SCOUT)
def scout_dashboard(request):
    """A scout's home screen: new talent and quick searches by position."""
    profile = ScoutProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.info(request, "Tell players who you are before you start searching.")
        return redirect("scouting:edit_profile")

    players = visible_players()
    week_ago = timezone.now() - timedelta(days=7)
    return render(
        request,
        "scouting/dashboard_scout.html",
        {
            "profile": profile,
            "total_players": players.count(),
            "new_this_week": players.filter(created_at__gte=week_ago).count(),
            "with_videos": players.filter(video_count__gt=0).count(),
            "newest": players[:6],
            "highlights": players.filter(video_count__gt=0)[:3],
            "positions": [(label, search_url(position=code)) for code, label in POSITIONS],
        },
    )


@role_required(User.Role.ACADEMY)
def academy_dashboard(request):
    """An academy's home screen: players by age group and players nearby."""
    profile = ScoutProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.info(request, "Tell players about your academy before you start searching.")
        return redirect("scouting:edit_profile")

    players = visible_players()
    age_groups = [
        {
            "label": label,
            "ages": f"{low}–{high}" if high < 40 else f"{low}+",
            "count": filter_players(players, {"age_min": low, "age_max": high}).count(),
            "url": search_url(age_min=low, age_max=high),
        }
        for label, low, high in AGE_GROUPS
    ]
    nearby = players.filter(district=profile.district)
    return render(
        request,
        "scouting/dashboard_academy.html",
        {
            "profile": profile,
            "age_groups": age_groups,
            "open_to_trials": players.filter(open_to_trials=True).count(),
            "nearby_count": nearby.count(),
            "nearby": nearby[:6],
            "nearby_url": search_url(district=profile.district),
        },
    )
