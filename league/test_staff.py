from collections import Counter
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Division, Game, League
from .services import save_roster, schedule_games


class StaffFlow(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("director", is_staff=True)
        self.client.force_login(self.user)

    def wizard_post(self, step, data):
        return self.client.post(reverse("wizard", args=[self.league.pk, step]), data, follow=True)

    def build_league(self):
        response = self.client.post(reverse("create"), {
            "name": "Four weeks at Waco", "format": "weekly", "num_sessions": 4,
            "start_date": timezone.localdate(), "courts": 3, "score_target": 11, "score_lock_days": 7,
        }, follow=True)
        self.assertContains(response, "Set up divisions")
        self.league = League.objects.get()
        response = self.wizard_post("divisions", {"form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 0,
                "form-0-kind": "men", "form-0-level": "intermediate", "form-0-courts_allowed": 3,
                "form-0-games_per_session": "4"})
        self.assertContains(response, "Add the players")
        self.division = Division.objects.get()
        response = self.wizard_post("roster", {f"{self.division.pk}-names": "A / B\nC / D\nE / F\nG / H"})
        self.assertContains(response, "Generate schedule")
        self.assertContains(self.wizard_post("generate", {}), "Review schedule")
        self.assertContains(self.wizard_post("review", {}), "Schedule published")
        self.league.refresh_from_db()

    def test_wizard_publishes_rachels_league_once(self):
        self.build_league()
        self.assertEqual(self.league.status, "scheduled")
        self.assertEqual(self.league.sessions.count(), 4)
        self.assertEqual(self.division.games.count(), 32)
        counts, pairs = Counter(), Counter()
        for g in self.division.games.all():
            counts.update((g.team_a_id, g.team_b_id))
            pairs[tuple(sorted((g.team_a_id, g.team_b_id)))] += 1
            self.assertLessEqual(g.court, 3)
        self.assertEqual(set(counts.values()), {16})
        self.assertEqual(sorted(pairs.values()), [5,5,5,5,6,6])
        self.wizard_post("generate", {})
        self.assertEqual(Game.objects.count(), 32)
        self.assertContains(self.client.get(reverse("manage", args=[self.division.pk])), "Division codes")

    def test_regeneration_preserves_past_and_scored_sessions(self):
        self.build_league()
        sessions = list(self.league.sessions.all())
        sessions[0].date = timezone.localdate() - timedelta(days=1)
        sessions[0].save()
        game = sessions[1].games.first()
        self.client.post(reverse("edit_score", args=[self.division.pk, game.pk]), {"score_a": 11, "score_b": 10})
        fixed = set(Game.objects.filter(session__in=sessions[:2]).values_list("id", flat=True))
        old_future = set(Game.objects.filter(session__in=sessions[2:]).values_list("id", flat=True))
        self.client.post(reverse("add_players", args=[self.division.pk]), {"names": "I / J"})
        self.client.post(reverse("future", args=[self.division.pk]))
        self.assertEqual(set(Game.objects.filter(session__in=sessions[:2]).values_list("id", flat=True)), fixed)
        self.assertFalse(Game.objects.filter(pk__in=old_future).exists())
        self.assertEqual(game.edits.count(), 1)
        self.assertEqual(self.division.teams.count(), 5)

    def test_regeneration_skips_session_with_score_in_another_division(self):
        self.build_league()
        other = Division.objects.create(league=self.league, level="beginner", kind="scramble",
                                        games_per_session=[1] * 4)
        save_roster(other, [[(name, "")] for name in "WXYZ"])
        sessions = list(self.league.sessions.all())
        schedule_games(other, sessions, {s.pk for s in sessions})
        game = other.games.first()
        self.client.post(reverse("edit_score", args=[other.pk, game.pk]), {"score_a": 11, "score_b": 8})
        original = set(self.division.games.filter(session=game.session).values_list("pk", flat=True))
        self.client.post(reverse("future", args=[self.division.pk]))
        self.assertEqual(set(self.division.games.filter(session=game.session).values_list("pk", flat=True)), original)

    def test_staff_access_and_self_removal(self):
        self.client.post(reverse("admins"), {"username":"helper", "password":"an example temporary passphrase"})
        helper = get_user_model().objects.get(username="helper")
        self.assertTrue(helper.is_staff)
        self.client.post(reverse("remove_admin", args=[helper.pk]))
        self.client.post(reverse("remove_admin", args=[self.user.pk]))
        helper.refresh_from_db()
        self.user.refresh_from_db()
        self.assertFalse(helper.is_staff)
        self.assertTrue(self.user.is_staff)

    def test_every_desk_url_requires_staff(self):
        regular = get_user_model().objects.create_user("visitor")
        routes = {"leagues": [], "create": [], "wizard": [1, "roster"], "manage": [1],
                  "add_players": [1], "new_code": [1, "join"], "future": [1],
                  "edit_score": [1, 1], "admins": [], "remove_admin": [1]}
        for user in (None, regular):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for name, args in routes.items():
                url = reverse(name, args=args)
                for method in (self.client.get, self.client.post):
                    self.assertRedirects(method(url), f"{reverse('login')}?next={url}", fetch_redirect_response=False)
            self.assertEqual(self.client.get("/admin/").status_code, 302)
