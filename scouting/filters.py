from datetime import date

from django.db.models import Exists, OuterRef, Q

from videos.models import PlayerVideo

# Sort choice -> ordering. "pk" breaks ties, so players with the same height
# or birthday never repeat or go missing between result pages.
SORT_ORDERS = {
    "updated": ("-updated_at", "-pk"),
    "newest": ("-created_at", "-pk"),
    "youngest": ("-date_of_birth", "-pk"),
    "tallest": ("-height_cm", "-pk"),
}


def sort_players(queryset, sort=""):
    """Order players by one of SORT_ORDERS; recently updated first by default."""
    return queryset.order_by(*SORT_ORDERS.get(sort, SORT_ORDERS["updated"]))


def years_ago(years, today=None):
    """The date exactly `years` years before today (29 Feb safe)."""
    today = today or date.today()
    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29 February in a non-leap year
        return today.replace(year=today.year - years, day=28)


def filter_players(queryset, data, today=None):
    """Apply the scout search form's cleaned data to a PlayerProfile queryset."""
    position = data.get("position")
    if position:
        queryset = queryset.filter(Q(position=position) | Q(secondary_position=position))

    for field in ("district", "gender"):
        if data.get(field):
            queryset = queryset.filter(**{field: data[field]})

    foot = data.get("preferred_foot")
    if foot:
        queryset = queryset.filter(preferred_foot__in=[foot, "both"])

    if data.get("nationality"):
        queryset = queryset.filter(nationality__icontains=data["nationality"])

    # Age is stored as date of birth, so convert the age range to dates.
    if data.get("age_min") is not None:
        queryset = queryset.filter(date_of_birth__lte=years_ago(data["age_min"], today))
    if data.get("age_max") is not None:
        queryset = queryset.filter(date_of_birth__gt=years_ago(data["age_max"] + 1, today))

    if data.get("min_height"):
        queryset = queryset.filter(height_cm__gte=data["min_height"])

    if data.get("open_to_trials"):
        queryset = queryset.filter(open_to_trials=True)

    if data.get("has_videos"):
        queryset = queryset.filter(Exists(PlayerVideo.objects.filter(player=OuterRef("pk"))))

    text = data.get("q")
    if text:
        queryset = queryset.filter(
            Q(user__first_name__icontains=text)
            | Q(user__last_name__icontains=text)
            | Q(current_team__icontains=text)
            | Q(training_pitch__icontains=text)
        )

    return queryset
