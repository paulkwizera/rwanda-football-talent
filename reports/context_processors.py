from django.utils.functional import SimpleLazyObject

from .models import AccountReport


def open_reports(request):
    """The number on an admin's "Reports" link. Only counted if a page shows it."""
    user = getattr(request, "user", None)
    if user is None or not user.is_staff:
        return {"open_reports": 0}
    return {
        "open_reports": SimpleLazyObject(
            lambda: AccountReport.objects.filter(is_handled=False).count()
        )
    }
