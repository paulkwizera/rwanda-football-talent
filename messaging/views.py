from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import recruiter_required
from players.models import PlayerProfile

from .forms import MessageForm
from .models import Conversation, Message


def conversations_for(user):
    """Only the scout and the player in a conversation can open it."""
    return Conversation.objects.filter(
        Q(recruiter=user) | Q(player__user=user)
    ).select_related("recruiter__scout_profile", "player__user")


@login_required
def inbox(request):
    latest = Message.objects.filter(conversation=OuterRef("pk")).order_by("-created_at", "-pk")
    conversations = (
        conversations_for(request.user)
        .annotate(
            last_body=Subquery(latest.values("body")[:1]),
            last_at=Subquery(latest.values("created_at")[:1]),
            unread=Count(
                "thread",
                filter=Q(thread__read_at__isnull=True) & ~Q(thread__sender=request.user),
            ),
        )
        .order_by("-last_at", "-pk")
    )
    page = Paginator(conversations, 20).get_page(request.GET.get("page"))
    return render(request, "messaging/inbox.html", {"page": page})


@recruiter_required
def start(request, player_pk):
    """Write the first message to a player. The conversation is created with it."""
    if not request.user.is_verified_recruiter:
        raise PermissionDenied
    player = get_object_or_404(
        PlayerProfile.objects.select_related("user"), pk=player_pk, is_visible=True
    )
    if not player.can_be_messaged:
        messages.error(request, f"{player.user} can't receive messages yet.")
        return redirect("players:detail", pk=player.pk)

    form = MessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            conversation, _ = Conversation.objects.get_or_create(
                recruiter=request.user, player=player
            )
            save_message(form, conversation, request.user)
        return redirect("messaging:conversation", pk=conversation.pk)

    existing = Conversation.objects.filter(recruiter=request.user, player=player).first()
    if existing and request.method != "POST":
        return redirect("messaging:conversation", pk=existing.pk)
    return render(
        request,
        "messaging/start.html",
        {"player": player, "form": form, "is_recruiter": True, "show_guardian": True},
    )


@login_required
def conversation(request, pk):
    chat = get_object_or_404(conversations_for(request.user), pk=pk)
    form = MessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if not chat.is_open:
            messages.error(request, "This conversation is closed, so your message wasn't sent.")
            return redirect("messaging:conversation", pk=chat.pk)
        if form.is_valid():
            save_message(form, chat, request.user)
            return redirect("messaging:conversation", pk=chat.pk)

    # Mark only the messages on this page, not one that arrives meanwhile.
    thread = list(chat.thread.select_related("sender"))
    unread = [m.pk for m in thread if m.read_at is None and m.sender_id != request.user.id]
    if unread:
        Message.objects.filter(pk__in=unread).update(read_at=timezone.now())

    is_recruiter = chat.recruiter_id == request.user.id
    return render(
        request,
        "messaging/conversation.html",
        {
            "chat": chat,
            "player": chat.player,
            "thread": thread,
            "form": form,
            "is_recruiter": is_recruiter,
            "can_invite": is_recruiter and chat.is_open and chat.player.can_be_invited,
            # The same rule as on the player's profile.
            "show_guardian": request.user.is_verified_recruiter and chat.player.is_visible,
        },
    )


def save_message(form, conversation, sender):
    message = form.save(commit=False)
    message.conversation = conversation
    message.sender = sender
    message.save()
