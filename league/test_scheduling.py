from collections import Counter
from itertools import chain, combinations
from unittest import TestCase

from .scheduling.round_robin import team_schedule
from .scheduling.scramble import scramble_schedule


class ScheduleTests(TestCase):
    def team_counts(self, schedule, courts):
        played, pairs = Counter(), Counter()
        for session in schedule:
            for rnd in session:
                seen = set()
                for wave in rnd:
                    self.assertLessEqual(len(wave), courts)
                    self.assertEqual([g.court for g in wave], list(range(1, len(wave) + 1)))
                    for game in wave:
                        self.assertTrue(seen.isdisjoint((game.a, game.b)))
                        seen.update((game.a, game.b))
                        played.update((game.a, game.b))
                        pairs[tuple(sorted((game.a, game.b)))] += 1
        return played, pairs

    def test_four_weeks_four_teams(self):
        schedule = team_schedule(range(4), [4]*4, 3)
        self.assertEqual(len(schedule), 4)
        played, pairs = self.team_counts(schedule, 3)
        self.assertEqual(list(played.values()), [16]*4)
        self.assertEqual(sorted(pairs.values()), [5, 5, 5, 5, 6, 6])
        for week in schedule:
            self.assertEqual(set(self.team_counts([week], 3)[0].values()), {4})
        self.assertNotEqual(schedule[0][0], schedule[1][0])

    def test_eight_teams_double_round_robin(self):
        schedule = team_schedule(range(8), [6, 8], 3)
        played, pairs = self.team_counts(schedule, 3)
        self.assertEqual(played, Counter({i: 14 for i in range(8)}))
        self.assertEqual(pairs, Counter({p: 2 for p in combinations(range(8), 2)}))
        self.assertEqual([len(w) for w in schedule[0][0]], [3, 1])

    def test_odd_teams_byes_and_balance(self):
        for size in (3, 5, 7, 9):
            for counts in ([size-1], [1, 2, 4]):
                schedule = team_schedule(range(size), counts, 2)
                played, pairs = self.team_counts(schedule, 2)
                self.assertEqual(sum(pairs.values()), size * sum(counts) // 2)
                self.assertLessEqual(max(played.values()) - min(played.values()), 1)
                if counts == [size-1]:
                    self.assertEqual(len(schedule[0]), size)
                    self.assertEqual(set(pairs), set(combinations(range(size), 2)))
                self.assertTrue(all(sum(map(len, rnd))*2 < size for s in schedule for rnd in s))

    def test_even_week_after_odd_week_has_exact_game_count(self):
        for size in (3, 5, 7, 9):
            counts = [1, 2, 4, 3, 1, 6, 1]
            schedule = team_schedule(range(size), counts, 3)
            for n, session in zip(counts, schedule):
                played, _ = self.team_counts([session], 3)
                totals = [played[i] for i in range(size)]
                self.assertLessEqual(max(totals) - min(totals), 1)
                if n % 2 == 0:
                    self.assertEqual(set(totals), {n})
            played, _ = self.team_counts(schedule, 3)
            self.assertEqual(set(played.values()), {sum(counts)})

    def test_seven_player_scramble(self):
        schedule = scramble_schedule(range(7), [5, 5, 1], 3, 42)
        self.assertEqual(schedule, scramble_schedule(range(7), [5, 5, 1], 3, 42))
        played, partners = Counter(), Counter()
        for i, rnd in enumerate(chain.from_iterable(schedule)):
            games = list(chain.from_iterable(rnd))
            self.assertEqual(len(games), 1)
            sides = [side for game in games for side in (game.a, game.b)]
            people = list(chain.from_iterable(sides))
            self.assertEqual(len(set(people)), len(people))
            played.update(people)
            partners.update(sides)
            if i < 10:
                self.assertEqual(max(partners.values()), 1)
        self.assertEqual(len(partners), 21)
        self.assertLessEqual(max(played.values()) - min(played.values()), 1)

    def test_scramble_waves_and_simultaneous_games(self):
        schedule = scramble_schedule(range(12), [3], 2, 7)
        for rnd in schedule[0]:
            self.assertEqual([len(w) for w in rnd], [2, 1])
            people = [p for wave in rnd for g in wave for p in g.a + g.b]
            self.assertEqual(len(set(people)), 12)
