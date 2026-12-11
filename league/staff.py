from functools import partial

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import DivisionForms, LeagueForm, RosterForm, ScoreForm, StaffForm
from .models import Division, DivisionCode, Game, League
from .services import draft_step, games_for, generate, record_score, regenerate, save_roster
from .standings import standings

staff_only = partial(staff_member_required, login_url="login")
STEPS = [("settings", "Settings"), ("divisions", "Divisions"), ("roster", "Roster"),
         ("generate", "Generate"), ("review", "Review")]


@staff_only
def leagues(request):
    return render(request, "league/leagues.html", {"leagues": League.objects.prefetch_related("divisions").order_by("-start_date", "-pk")})


@staff_only
def create(request):
    form = LeagueForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        return redirect("wizard", form.save().pk, "divisions")
    return render(request, "league/wizard.html", {"step": "settings", "form": form, "wizard_steps": STEPS})


@staff_only
@transaction.atomic
def wizard(request, pk, step):
    query = League.objects.select_for_update() if request.method == "POST" else League.objects
    league = get_object_or_404(query, pk=pk)
    if league.status != League.Status.DRAFT:
        return redirect("leagues")
    current = draft_step(league)
    if step != current:
        return redirect("wizard", pk, current)
    context = {"league": league, "step": step, "wizard_steps": STEPS}
    data = request.POST if request.method == "POST" else None
    if step == "divisions":
        formset = DivisionForms(data, form_kwargs={"league": league})
        context["formset"] = formset
        if data is not None and formset.is_valid():
            for item in formset.cleaned_data:
                if item:
                    Division.objects.create(league=league, **item)
            return redirect("wizard", pk, "roster")
    elif step == "roster":
        entries = [(d, RosterForm(data, division=d, prefix=str(d.pk))) for d in league.divisions.order_by("pk")]
        context["entries"] = entries
        if data is not None and all([form.is_valid() for _, form in entries]):
            for division, form in entries:
                save_roster(division, form.cleaned_data["names"])
            return redirect("wizard", pk, "generate")
    elif step == "generate" and data is not None:
        generate(pk)
        return redirect("wizard", pk, "review")
    elif step == "review":
        if data is not None:
            league.status = League.Status.SCHEDULED
            league.save(update_fields=["status"])
            messages.success(request, "Schedule published. Division codes are ready to share.")
            return redirect("leagues")
        context["previews"] = [(d, games_for(d)) for d in league.divisions.all()]
    return render(request, "league/wizard.html", context)


@staff_only
def division(request, pk):
    d = get_object_or_404(Division.objects.select_related("league"), pk=pk)
    return render(request, "league/manage.html", {"division": d, "games": games_for(d), "rows": standings(d),
                                                  "roster_form": RosterForm(division=d, adding=True)})


@staff_only
@require_POST
@transaction.atomic
def add_players(request, pk):
    d = get_object_or_404(Division.objects.select_for_update(), pk=pk)
    form = RosterForm(request.POST, division=d, adding=True)
    if form.is_valid():
        save_roster(d, form.cleaned_data["names"])
        messages.success(request, "Roster updated. Regenerate future sessions to include the new players.")
        return redirect("manage", pk)
    return render(request, "league/manage.html", {"division": d, "games": games_for(d), "rows": standings(d), "roster_form": form})


@staff_only
@require_POST
def new_code(request, pk, role):
    d = get_object_or_404(Division, pk=pk)
    get_object_or_404(DivisionCode, division=d, role=role)
    d.replace_code(role)
    messages.success(request, "Code replaced.")
    return redirect("manage", pk)


@staff_only
@require_POST
def future(request, pk):
    count = regenerate(get_object_or_404(Division, pk=pk))
    messages.success(request, f"Regenerated {count} unscored sessions.")
    return redirect("manage", pk)


@staff_only
@transaction.atomic
def edit_score(request, pk, game_id):
    d = get_object_or_404(Division.objects.select_for_update(), pk=pk)
    game = get_object_or_404(Game.objects.select_for_update(), division=d, pk=game_id)
    form = ScoreForm(request.POST or None, game=game, initial={"score_a": game.score_a, "score_b": game.score_b})
    if request.method == "POST" and form.is_valid():
        record_score(game, form.cleaned_data, request.user.get_username())
        messages.success(request, "Score saved.")
        return redirect("manage", pk)
    return render(request, "league/score.html", {"game": game, "form": form, "audit": game.edits.all(), "staff_edit": True})


@staff_only
def admins(request):
    form = StaffForm(request.POST or None)
    users = get_user_model().objects
    if request.method == "POST" and form.is_valid():
        users.create_user(**form.cleaned_data, is_staff=True)
        messages.success(request, "Admin added.")
        return redirect("admins")
    return render(request, "league/admins.html", {"admins": users.filter(is_staff=True).order_by("username"), "form": form})


@staff_only
@require_POST
def remove_admin(request, pk):
    if request.user.pk == pk:
        messages.error(request, "You cannot remove your own access.")
    else:
        get_user_model().objects.filter(pk=pk, is_staff=True).update(is_staff=False)
        messages.success(request, "Admin access removed.")
    return redirect("admins")
