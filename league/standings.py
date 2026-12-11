from dataclasses import dataclass

from .models import Division


@dataclass
class Row:
    name: str
    wins: int = 0
    losses: int = 0
    points: int = 0
    against: int = 0

    @property
    def differential(self):
        return self.points - self.against

    def record(self, scored, conceded):
        self.wins += int(scored > conceded)
        self.losses += int(scored < conceded)
        self.points += scored
        self.against += conceded


def ranked(rows):
    return sorted(rows, key=lambda r: (-r.wins, -r.points, -r.differential, r.name.casefold(), r.name))


def standings(division):
    scramble = division.kind == Division.Kind.SCRAMBLE
    roster = division.players.all() if scramble else division.teams.select_related("player1", "player2")
    rows = {entry.pk: Row(str(entry)) for entry in roster.order_by("pk")}
    scores = division.games.filter(score_a__isnull=False, score_b__isnull=False).order_by()
    for game in scores:
        a = (game.a1_id, game.a2_id) if scramble else (game.team_a_id,)
        b = (game.b1_id, game.b2_id) if scramble else (game.team_b_id,)
        for entry in a:
            rows[entry].record(game.score_a, game.score_b)
        for entry in b:
            rows[entry].record(game.score_b, game.score_a)
    return ranked(rows.values())
