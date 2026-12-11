from datetime import date

from django.test import SimpleTestCase, TestCase

from .models import Division, Game, League, Player, Session, Team
from .standings import Row, ranked, standings


class RankingTests(SimpleTestCase):
    def test_each_tiebreak(self):
        cases = [
            (Row("Zed", wins=2, points=22), Row("Ada", wins=1, points=40)),
            (Row("Zed", wins=1, points=15, against=20), Row("Ada", wins=1, points=14)),
            (Row("Zed", wins=1, points=15, against=6), Row("Ada", wins=1, points=15, against=7)),
            (Row("ada"), Row("Zed")),
        ]
        for first, second in cases:
            with self.subTest(first=first, second=second):
                self.assertEqual(ranked([second, first]), [first, second])


class StandingTests(TestCase):
    def test_credit_team_or_both_partners_and_skip_open_games(self):
        league = League.objects.create(name="Winter", start_date=date.today())
        session = Session.objects.create(league=league, number=1, date=league.start_date)
        for kind in ("men", "scramble"):
            division = Division.objects.create(league=league, kind=kind, level="beginner")
            a,b,c,d = [Player.objects.create(name=n, division=division) for n in "ABCD"]
            if kind == "men":
                sides = dict(team_a=Team.objects.create(division=division, player1=a, player2=b),
                             team_b=Team.objects.create(division=division, player1=c, player2=d))
            else:
                sides = dict(a1=a, a2=b, b1=c, b2=d)
            slot = dict(session=session, division=division, court=1, wave=1, **sides)
            Game.objects.create(**slot, round=1, score_a=11, score_b=6)
            Game.objects.create(**slot, round=2)
            rows = standings(division)
            self.assertEqual(len(rows), 2 if kind=="men" else 4)
            for row in rows[:len(rows)//2]:
                self.assertEqual((row.wins,row.losses,row.points,row.differential), (1,0,11,5))
            for row in rows[len(rows)//2:]:
                self.assertEqual((row.wins,row.losses,row.points,row.differential), (0,1,6,-5))
