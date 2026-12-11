from itertools import cycle

from .courts import check_inputs, waves


def _circle_rounds(teams):
    ring = list(teams)
    for _ in range(len(ring) - 1):
        yield list(zip(ring[:len(ring) // 2], reversed(ring)))
        ring = [ring[0], ring[-1], *ring[1:-1]]


def _odd_pairs(teams):
    # Walecki's circle construction. Each rotation traces one Hamiltonian
    # cycle. Taking alternate edges visits every team before a second visit.
    fixed, ring = teams[0], teams[1:]
    size = len(ring)
    for start in range(size // 2):
        tour = [fixed, ring[start]]
        for i in range(1, size // 2):
            tour.extend((ring[(start - i) % size], ring[(start + i) % size]))
        tour.append(ring[(start - size // 2) % size])
        for i in range(len(tour)):
            yield tour[2 * i % len(tour)], tour[(2 * i + 1) % len(tour)]


def team_schedule(team_ids, games_per_team_per_session, courts):
    teams = list(team_ids)
    check_inputs(teams, games_per_team_per_session, courts, 2)
    if len(teams) % 2 == 0:
        rounds = cycle(_circle_rounds(teams))
        return [[waves(next(rounds), courts) for _ in range(n)] for n in games_per_team_per_session]

    # An odd number of teams cannot all play an odd number of games.
    # Carry the fractional game into the following session.
    pairs = cycle(_odd_pairs(teams))
    schedule = []
    carry = 0
    for n in games_per_team_per_session:
        games, carry = divmod(n * len(teams) + carry, 2)
        session, current, occupied = [], [], set()
        for _ in range(games):
            a, b = next(pairs)
            if a in occupied or b in occupied:
                session.append(waves(current, courts))
                current, occupied = [], set()
            current.append((a, b))
            occupied.update((a, b))
        session.append(waves(current, courts))
        schedule.append(session)
    return schedule
