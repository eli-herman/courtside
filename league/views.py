from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import codes
from .forms import ScoreForm
from .models import Division, DivisionCode, Game, League
from .services import games_for, record_score
from .standings import standings


def home(request):
    error = ""
    if request.method == "POST":
        value = codes.normalize(request.POST.get("code", ""))
        grant = DivisionCode.objects.exclude(division__league__status=League.Status.DRAFT).filter(value=value).first()
        if grant and len(value) == 6:
            if request.session.get("division_id") != grant.division_id:
                request.session.pop("player_id", None)
            request.session.update({"division_id": grant.division_id, "can_edit": grant.role == "join", "division_code": value})
            return redirect("division_home")
        error = "That code didn’t match a published division. Check the six characters and try again."
    return render(request, "league/home.html", {"error": error})


def current_grant(request):
    return DivisionCode.objects.select_related("division__league").exclude(
        division__league__status=League.Status.DRAFT).filter(
        division_id=request.session.get("division_id"), value=request.session.get("division_code")).first()


def _live_waves(games, today):
    active = {}
    for game in games:
        if game.session.date == today and game.score_a is None:
            active.setdefault((game.round, game.wave), []).append(game.court)
    return list(active.items())[:2]


def division_home(request):
    grant = current_grant(request)
    if not grant:
        return redirect("home")
    division = grant.division
    tab = request.GET.get("tab", "schedule")
    context = {"division": division, "tab": tab, "can_edit": grant.role == "join"}
    if tab == "standings":
        context["rows"] = standings(division)
    elif tab == "my-games":
        player = division.players.filter(pk=request.session.get("player_id")).first()
        context.update(player=player, roster=division.players.order_by("name", "pk"))
        if player:
            matches = (Q(team_a__player1=player) | Q(team_a__player2=player) |
                       Q(team_b__player1=player) | Q(team_b__player2=player) |
                       Q(a1=player) | Q(a2=player) | Q(b1=player) | Q(b2=player))
            context["games"] = games_for(division).filter(matches)
    elif tab == "schedule":
        sessions = list(division.league.sessions.all())
        today = timezone.localdate()
        selected = next((s for s in sessions if s.date >= today), sessions[-1] if sessions else None)
        if "session" in request.GET:
            selected = next((s for s in sessions if str(s.number) == request.GET["session"]), None)
            if not selected:
                raise Http404("Unknown session")
        games = list(games_for(division).filter(session=selected)) if selected else []
        context.update(sessions=sessions, selected=selected, games=games, live=_live_waves(games, today))
    else:
        raise Http404("Unknown tab")
    return render(request, "league/division.html", context)


@require_POST
def choose_player(request):
    grant = current_grant(request)
    if not grant:
        return redirect("home")
    value = request.POST.get("player", "")
    if not value.isascii() or not value.isdecimal() or len(value) > 18:
        raise Http404("Unknown player")
    player = get_object_or_404(grant.division.players, pk=value)
    request.session["player_id"] = player.pk
    return redirect(reverse("division_home") + "?tab=my-games")


@transaction.atomic
def player_score(request, pk):
    grant = current_grant(request)
    if not grant or grant.role != "join":
        raise PermissionDenied
    division = grant.division
    if request.method == "POST":
        Division.objects.select_for_update().get(pk=division.pk)
    games = Game.objects.select_for_update() if request.method == "POST" else Game.objects
    game = get_object_or_404(games, pk=pk, division=division)
    if game.is_locked:
        raise PermissionDenied
    remembered = division.players.filter(pk=request.session.get("player_id")).first()
    form = ScoreForm(request.POST if request.method == "POST" else None, game=game, player=True,
                     initial={"score_a": game.score_a, "score_b": game.score_b, "name": remembered.name if remembered else ""})
    if request.method == "POST" and form.is_valid():
        who = f"{form.cleaned_data['name']} ({codes.display(grant.value)})"
        record_score(game, form.cleaned_data, who)
        messages.success(request, "Score saved. Standings updated.")
        return redirect(reverse("division_home") + f"?session={game.session.number}")
    return render(request, "league/score.html", {"game": game, "form": form})
