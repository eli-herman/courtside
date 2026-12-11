from collections import Counter
from itertools import combinations
from random import Random

from .courts import check_inputs, waves


def _pairings(pool, rng):
    # Bound work per court on larger rosters. On small rosters consider
    # every foursome and all three possible partner arrangements.
    groups = combinations(pool, 4) if len(pool) <= 9 else (sorted(rng.sample(pool, 4)) for _ in range(50))
    for a, b, c, d in groups:
        yield (a, b), (c, d)
        yield (a, c), (b, d)
        yield (a, d), (b, c)


def _opponents(a, b):
    return [tuple(sorted((i, j))) for i in a for j in b]


def _attempt(size, count, rng):
    partners, opponents = Counter(), Counter()
    played = [0] * size
    result, partner_cost, opponent_cost, first_repeat = [], 0, 0, count
    for round_index in range(count):
        available = list(range(size))
        games = []
        while len(available) >= 4:
            def rank(match):
                a, b = match
                return (partners[a] + partners[b],
                        sum(opponents[p] for p in _opponents(a, b)),
                        sum(played[i] for i in a + b), rng.random())

            a, b = min(_pairings(available, rng), key=rank)
            repeats = partners[a] + partners[b]
            if repeats:
                first_repeat = min(first_repeat, round_index)
            partner_cost += repeats
            partners.update((a, b))
            across = _opponents(a, b)
            opponent_cost += sum(opponents[p] for p in across)
            opponents.update(across)
            for i in a + b:
                played[i] += 1
                available.remove(i)
            games.append((a, b))
        result.append(games)
    spread = max(played) - min(played)
    # Reject unfair restarts first. Among fair candidates, defer the first
    # partner repeat, then minimize total partner and opponent repetitions.
    quality = (max(0, spread - 1), -first_repeat, partner_cost, opponent_cost, spread)
    return quality, result


def scramble_schedule(player_ids, rounds_per_session, courts, seed):
    players = list(player_ids)
    check_inputs(players, rounds_per_session, courts, 4)
    rng = Random(seed)
    total = sum(rounds_per_session)
    best = None
    for _ in range(40 if len(players) <= 9 else 12):
        quality, rounds = _attempt(len(players), total, rng)
        if best is None or quality < best:
            best, selected = quality, rounds
    rounds = iter(selected)
    schedule = []
    for count in rounds_per_session:
        session = []
        for _ in range(count):
            games = [(tuple(players[i] for i in a), tuple(players[i] for i in b)) for a, b in next(rounds)]
            session.append(waves(games, courts))
        schedule.append(session)
    return schedule
