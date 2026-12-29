from django.utils.functional import SimpleLazyObject

from .models import TrialInvite


def waiting_trials(request):
    """The number on a player's "Trials" link. Only counted if a page shows it."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or not user.is_player:
        return {"waiting_trials": 0}
    return {"waiting_trials": SimpleLazyObject(lambda: count_waiting(user))}


def count_waiting(user):
    invites = TrialInvite.objects.for_user(user).active()
    return sum(invite.can_accept for invite in invites)
