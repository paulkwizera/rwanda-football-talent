from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.generic import CreateView

from .forms import SignUpForm
from .models import User


def signup_choice(request):
    """Let the visitor pick: player, scout or academy."""
    return render(request, "accounts/signup_choice.html")


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"

    def dispatch(self, request, *args, **kwargs):
        self.role = kwargs["role"]
        if self.role not in User.Role.values:
            raise Http404("Unknown account type")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["role_label"] = User.Role(self.role).label
        return context

    def form_valid(self, form):
        user = form.save(commit=False)
        user.role = self.role
        user.save()
        login(self.request, user)
        messages.success(self.request, "Welcome! Let's finish your profile.")
        if user.is_player:
            return redirect("players:edit_profile")
        return redirect("scouting:edit_profile")


@login_required
def dashboard(request):
    """After login, each kind of account gets its own home screen."""
    # Imported here because those apps import from accounts.
    from players.views import player_dashboard
    from scouting.views import academy_dashboard, scout_dashboard

    screens = {
        User.Role.PLAYER: player_dashboard,
        User.Role.SCOUT: scout_dashboard,
        User.Role.ACADEMY: academy_dashboard,
    }
    screen = screens.get(request.user.role)
    if screen is None:  # e.g. an admin account with an unknown role
        return redirect("home")
    return screen(request)
