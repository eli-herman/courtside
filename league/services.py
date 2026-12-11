from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Division, Game, League, Player, ScoreEdit, Session, Team
from .scheduling.round_robin import team_schedule
from .scheduling.scramble import scramble_schedule


def save_roster(division, groups):
    for members in groups:
        players = [Player.objects.create(division=division, name=name, gender=gender) for name, gender in members]
        if len(players) == 2:
            Team.objects.create(division=division, player1=players[0], player2=players[1])


def schedule_games(division, sessions, eligible):
    scramble = division.kind == Division.Kind.SCRAMBLE
    roster = division.players if scramble else division.teams
    ids = list(roster.order_by("pk").values_list("pk", flat=True))
    args = (ids, division.games_per_session, division.courts_allowed)
    schedule = scramble_schedule(*args, seed=division.pk) if scramble else team_schedule(*args)
    games = []
    for session, rounds in zip(sessions, schedule, strict=True):
        if session.pk not in eligible:
            continue
        for rnd, waves in enumerate(rounds, 1):
            for wave, matches in enumerate(waves, 1):
                for match in matches:
                    if scramble:
                        sides = dict(a1_id=match.a[0], a2_id=match.a[1], b1_id=match.b[0], b2_id=match.b[1])
                    else:
                        sides = dict(team_a_id=match.a, team_b_id=match.b)
                    games.append(Game(division=division, session=session, round=rnd, wave=wave, court=match.court, **sides))
    Game.objects.bulk_create(games)


@transaction.atomic
def generate(league_id):
    league = League.objects.select_for_update().get(pk=league_id)
    if league.status != League.Status.DRAFT or league.sessions.exists():
        return
    sessions = [Session.objects.create(league=league, number=i+1, date=league.start_date + timedelta(weeks=i))
                for i in range(league.num_sessions)]
    for division in league.divisions.all():
        schedule_games(division, sessions, {s.pk for s in sessions})


@transaction.atomic
def regenerate(division):
    # Both score writers and schedule writers lock the division first.
    Division.objects.select_for_update().get(pk=division.pk)
    sessions = list(division.league.sessions.select_for_update())
    scored = set(Game.objects.filter(session__league=division.league, score_a__isnull=False)
                 .values_list("session_id", flat=True))
    eligible = {s.pk for s in sessions if s.date >= timezone.localdate() and s.pk not in scored}
    if eligible:
        division.games.filter(session_id__in=eligible).delete()
        schedule_games(division, sessions, eligible)
    return len(eligible)


def games_for(division):
    return division.games.select_related("session", "division__league",
        "team_a__player1", "team_a__player2", "team_b__player1", "team_b__player2",
        "a1", "a2", "b1", "b2")


def record_score(game, data, who):
    # Serialize the first score in any division with session regeneration.
    Session.objects.select_for_update().get(pk=game.session_id)
    ScoreEdit.objects.create(game=game, old_a=game.score_a, old_b=game.score_b,
                             new_a=data["score_a"], new_b=data["score_b"], who=who)
    game.score_a, game.score_b = data["score_a"], data["score_b"]
    game.entered_at, game.entered_by = timezone.now(), who
    game.save(update_fields=["score_a", "score_b", "entered_at", "entered_by"])


def draft_step(league):
    if not league.divisions.exists():
        return "divisions"
    if league.divisions.filter(players__isnull=True).exists():
        return "roster"
    if not league.sessions.exists():
        return "generate"
    return "review"
