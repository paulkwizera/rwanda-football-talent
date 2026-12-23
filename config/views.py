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


COMMONS = "https://commons.wikimedia.org/wiki/File:"
CC0 = ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/")
CC_BY_SA = ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/")

# Every photo in static/img/photos must be listed here: most licences require it.
PHOTO_CREDITS = [
    {"image": "img/photos/hero-800.webp", "title": "Rwandan children playing", "author": "RWAYITARE250",
     "licence": CC_BY_SA, "source": COMMONS + "RWANDAN_CHILDREN_PLAYING.jpg"},
    {"image": "img/photos/goalpost-480.webp", "title": "Rwandan boy", "author": "Muhirehussein12",
     "licence": CC_BY_SA, "source": COMMONS + "Rwandan_boy.jpg"},
    {"image": "img/photos/turf-480.webp", "title": "Football for kids in Rwanda", "author": "Nibeza",
     "licence": CC0, "source": COMMONS + "Football_for_kids_in_Rwanda.jpg"},
    {"image": "img/photos/team-480.webp", "title": "Rwandan football team", "author": "Angebenine",
     "licence": CC_BY_SA, "source": COMMONS + "Rwandan_football_team.jpg"},
    {"image": "img/photos/stadium-800.webp", "title": "Internal settings of Amahoro Stadium in Rwanda",
     "author": "ROSEMURA250", "licence": CC_BY_SA,
     "source": COMMONS + "INTERNAL_SETTINGS_OF_AMAHORO_STADIUM_IN_RWANDA.jpg"},
]


def photo_credits(request):
    return render(request, "photo_credits.html", {"credits": PHOTO_CREDITS})
