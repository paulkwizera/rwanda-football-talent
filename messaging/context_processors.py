from django.utils.functional import SimpleLazyObject

from .models import Message


def unread_messages(request):
    """The number on the "Messages" link. Only counted if a page shows it."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {"unread_messages": 0}
    return {"unread_messages": SimpleLazyObject(lambda: Message.objects.unread_for(user).count())}
