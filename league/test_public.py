from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Division, League
from .services import generate, save_roster


class PublicFlow(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.league = League.objects.create(name="Winter doubles", start_date=timezone.localdate(), num_sessions=2)
        cls.division = Division.objects.create(league=cls.league, level="beginner", kind="men", games_per_session=[2, 2])
        save_roster(cls.division, [[("A", ""), ("B", "")], [("C", ""), ("D", "")]])
        cls.other = Division.objects.create(league=cls.league, level="advanced", kind="scramble", games_per_session=[1, 1])
        save_roster(cls.other, [[(p, "")] for p in "EFGHIJK"])
        generate(cls.league.pk)
        cls.league.status = League.Status.SCHEDULED
        cls.league.save()
        cls.division.codes.filter(role="join").update(value="ABCDEF")
        cls.game = cls.division.games.first()
        cls.url = reverse("player_score", args=[cls.game.pk])

    def enter(self, code):
        return self.client.post(reverse("home"), {"code": code}, follow=True)

    def test_normalization_tabs_and_remembered_player(self):
        for code in ("abc def", "ABC-DEF"):
            self.assertContains(self.enter(code), self.league.name)
            self.assertTrue(self.client.session["can_edit"])
            self.assertEqual(self.client.session["division_id"], self.division.pk)
        self.assertContains(self.client.get(reverse("division_home")), "Next")
        player = self.division.players.first()
        self.client.post(reverse("choose_player"), {"player":player.pk})
        response = self.client.get(reverse("division_home"), {"tab":"my-games"})
        self.assertEqual(response.context["player"], player)
        self.assertEqual(response.context["games"].count(), 4)
        self.enter(self.other.join_code)
        self.assertNotIn("player_id", self.client.session)
        self.assertEqual(self.client.post(reverse("choose_player"), {"player": player.pk}).status_code, 404)

    def test_score_standings_lock_and_admin_override(self):
        self.enter("abc def")
        self.assertContains(self.client.get(self.url), "Confirm score")
        for a,b in ((11,11), (10,8), (-1,11)):
            response = self.client.post(self.url, {"score_a":a, "score_b":b, "name":"A"})
            self.assertTrue(response.context["form"].errors)
        self.assertEqual(self.game.edits.count(), 0)
        self.client.post(self.url, {"score_a":11, "score_b":6, "name":"A"})
        response = self.client.get(reverse("division_home"), {"tab":"standings"})
        row = response.context["rows"][0]
        self.assertEqual((row.wins, row.losses, row.points, row.differential), (1,0,11,5))
        self.game.session.date = timezone.localdate() - timedelta(days=7)
        self.game.session.save()
        response = self.client.get(reverse("division_home"), {"session":1})
        self.assertContains(response, "Locked")
        self.assertNotContains(response, self.url)
        self.assertEqual(self.client.post(self.url, {"score_a":6,"score_b":11,"name":"B"}).status_code, 403)
        self.client.force_login(get_user_model().objects.create_user("rachel", is_staff=True))
        edit = reverse("edit_score", args=[self.division.pk,self.game.pk])
        self.client.post(edit, {"score_a":6, "score_b":11})
        first, second = self.game.edits.order_by("pk")
        self.assertEqual((first.old_a,first.new_a,first.who), (None,11,"A (ABC-DEF)"))
        self.assertEqual((second.old_a,second.old_b,second.new_a,second.new_b,second.who), (11,6,6,11,"rachel"))
        self.assertContains(self.client.get(edit), "11–6 → 6–11")

    def test_spectator_scope_and_code_rotation(self):
        self.enter(self.division.spectator_code)
        for tab in ("schedule","standings","my-games"):
            response = self.client.get(reverse("division_home"), {"tab":tab})
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, self.url)
        self.assertEqual(self.client.post(self.url, {"score_a":11,"score_b":8,"name":"B"}).status_code, 403)
        self.enter(self.other.join_code)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.enter("ABCDEF")
        self.division.replace_code("join")
        self.assertRedirects(self.client.get(reverse("division_home")), reverse("home"))
        self.assertEqual(self.client.post(self.url).status_code, 403)

    def test_drafts_cannot_be_opened_with_a_code(self):
        self.league.status = League.Status.DRAFT
        self.league.save()
        self.assertContains(self.enter("ABCDEF"), "didn’t match")
        self.assertNotIn("division_id", self.client.session)
