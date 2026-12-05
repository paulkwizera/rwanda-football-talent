from django.shortcuts import render

from accounts.models import User
from players.models import PlayerProfile


def home(request):
    context = {
        "player_count": PlayerProfile.objects.filter(is_visible=True).count(),
        "recruiter_count": User.objects.filter(
            role__in=[User.Role.SCOUT, User.Role.ACADEMY]
        ).count(),
    }
    return render(request, "home.html", context)
