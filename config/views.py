from django.db.models import Count
from django.shortcuts import render

from accounts.decorators import staff_required
from accounts.models import User
from players.choices import DISTRICTS, POSITIONS
from players.models import PlayerProfile
from scouting.filters import filter_players
from scouting.views import AGE_GROUPS


def home(request):
    context = {
        "player_count": PlayerProfile.objects.filter(is_visible=True).count(),
        "recruiter_count": User.objects.filter(
            role__in=[User.Role.SCOUT, User.Role.ACADEMY]
        ).count(),
    }
    return render(request, "home.html", context)


def count_by(players, field):
    """{value: number of players} for one field. Values nobody has are left out."""
    # order_by() clears the default ordering, which would split the groups.
    return dict(players.order_by().values_list(field).annotate(Count("pk")))


def largest(rows):
    """The biggest count in (label, count) rows: the full width of a table's bars."""
    return max(count for _, count in rows)


@staff_required
def stats(request):
    """Player numbers for admins. Counts hidden players too, but names nobody."""
    players = PlayerProfile.objects.all()
    total = players.count()
    visible = players.filter(is_visible=True).count()

    by_position = count_by(players, "position")
    by_district = count_by(players, "district")

    provinces = []
    for name, districts in DISTRICTS:
        rows = [(label, by_district.get(code, 0)) for code, label in districts]
        provinces.append(
            {"name": name, "districts": rows, "total": sum(count for _, count in rows)}
        )

    ages = [
        (label, filter_players(players, {"age_min": low, "age_max": high}).count())
        for label, low, high in AGE_GROUPS
    ]
    other_ages = total - sum(count for _, count in ages)
    if other_ages:
        ages.append(("Other ages", other_ages))

    positions = [(label, by_position.get(code, 0)) for code, label in POSITIONS]
    district_rows = [row for province in provinces for row in province["districts"]]

    return render(
        request,
        "stats.html",
        {
            "total": total,
            "visible": visible,
            "hidden": total - visible,
            "positions": positions,
            "position_max": largest(positions),
            "ages": ages,
            "age_max": largest(ages),
            "provinces": provinces,
            "district_max": largest(district_rows),
        },
    )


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
