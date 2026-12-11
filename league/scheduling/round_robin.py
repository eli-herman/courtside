from itertools import cycle

from .courts import check_inputs, waves


def _circle_rounds(teams):
    ring = list(teams)
    for _ in range(len(ring) - 1):
        yield list(zip(ring[:len(ring) // 2], reversed(ring)))
        ring = [ring[0], ring[-1], *ring[1:-1]]


def _odd_cycles(size):
    # Walecki's circle construction partitions the complete set of matchups
    # into Hamiltonian cycles. Each cycle gives every team exactly two games.
    ring_size = size - 1
    for start in range(ring_size // 2):
        tour = [ring_size, start]
        for i in range(1, ring_size // 2):
            tour.extend(((start - i) % ring_size, (start + i) % ring_size))
        tour.append((start - ring_size // 2) % ring_size)
        # Alternate edges so the first half is disjoint (one team sits out).
        yield [(tour[2*i % size], tour[(2*i + 1) % size]) for i in range(size)]


def _pack_block(pairs, size):
    # Circle rounds for odd rosters: each round pairs positions equidistant
    # from one bye. A complete cycle fits in precisely 'size' rounds.
    circle = [[] for _ in range(size)]
    compact = []
    occupied = []
    for a, b in pairs:
        circle[(a+b) % size].append((a, b))
        # Partial weeks may fit into fewer rounds by filling the earliest
        # round in which both teams are free.
        for index, busy in enumerate(occupied):
            if a not in busy and b not in busy:
                compact[index].append((a, b))
                busy.update((a, b))
                break
        else:
            compact.append([(a, b)])
            occupied.append({a, b})
    circle = [rnd for rnd in circle if rnd]
    return min((circle, compact), key=len)


def _odd_session(pairs, teams, courts):
    rounds, block, seen = [], [], set()
    for a, b in pairs:
        key = tuple(sorted((a, b)))
        if key in seen:
            rounds.extend(_pack_block(block, len(teams)))
            block, seen = [], set()
        block.append((a, b))
        seen.add(key)
    rounds.extend(_pack_block(block, len(teams)))
    return [waves([(teams[a], teams[b]) for a, b in rnd], courts) for rnd in rounds]


def team_schedule(team_ids, games_per_team_per_session, courts):
    teams = list(team_ids)
    check_inputs(teams, games_per_team_per_session, courts, 2)
    if len(teams) % 2 == 0:
        rounds = cycle(_circle_rounds(teams))
        return [[waves(next(rounds), courts) for _ in range(n)] for n in games_per_team_per_session]

    cycles = cycle(_odd_cycles(len(teams)))
    pending = []
    schedule = []
    for n in games_per_team_per_session:
        pairs = []
        # Complete an earlier half-cycle only when the requested count is odd.
        # Intervening even weeks use whole cycles and get exact weekly counts.
        finish_partial = n % 2 == 1 and bool(pending)
        if finish_partial:
            pairs.extend(pending)
            pending = []
        for _ in range(n // 2):
            pairs.extend(next(cycles))
        if n % 2 and not finish_partial:
            tour = next(cycles)
            middle = len(teams) // 2
            pairs.extend(tour[:middle])
            pending = tour[middle:]
        schedule.append(_odd_session(pairs, teams, courts))
    return schedule
