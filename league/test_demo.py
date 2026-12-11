from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings

from .models import Division, Game, League, ScoreEdit


class DemoTests(TestCase):
    @override_settings(DEBUG=True)
    def test_seed_is_repeatable_and_preserves_scores_and_password(self):
        first, again = StringIO(), StringIO()
        call_command("demo", stdout=first)
        game = Game.objects.filter(score_a__isnull=False).first()
        password_hash = get_user_model().objects.get(username="court-demo").password
        call_command("demo", stdout=again)
        self.assertIn("ACE-234", first.getvalue())
        self.assertIn("Password:", first.getvalue())
        self.assertIn("changepassword", again.getvalue())
        self.assertEqual(get_user_model().objects.get(username="court-demo").password, password_hash)
        self.assertEqual(League.objects.count(), 1)
        self.assertEqual(Division.objects.get(kind="men").teams.count(), 4)
        self.assertEqual(Division.objects.get(kind="scramble").players.count(), 7)
        self.assertTrue(Game.objects.filter(pk=game.pk, score_a=11).exists())
        self.assertEqual(ScoreEdit.objects.count(), 4)
