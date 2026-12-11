from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    a: object
    b: object
    court: int


def waves(pairs, courts):
    if courts < 1:
        raise ValueError("At least one court is required.")
    return [
        [Match(a, b, court) for court, (a, b) in enumerate(pairs[i:i + courts], 1)]
        for i in range(0, len(pairs), courts)
    ]


def check_inputs(ids, counts, courts, minimum):
    if len(ids) < minimum or len(set(ids)) != len(ids):
        raise ValueError(f"Supply at least {minimum} distinct participants.")
    if courts < 1 or any(not isinstance(n, int) or n < 1 for n in counts):
        raise ValueError("Courts and session counts must be positive.")
