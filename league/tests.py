from datetime import date
from unittest.mock import patch

from django.test import TestCase

from . import codes
from .models import Division, DivisionCode, League


class CodeTests(TestCase):
    def test_alphabet_and_entry(self):
        self.assertTrue(set("0O1IL").isdisjoint(codes.ALPHABET))
        for _ in range(50):
            self.assertRegex(codes.new_code(), r"^[A-HJKMNP-Z2-9]{6}$")
        for raw in ("abc def", "ABC-DEF"):
            self.assertEqual(codes.normalize(raw), "ABCDEF")
        self.assertEqual(codes.display("ABCDEF"), "ABC-DEF")

    def test_shared_namespace_and_collision_retry(self):
        league = League.objects.create(name="Winter league", start_date=date.today())
        first = Division.objects.create(league=league, level="beginner", kind="mixed")
        with patch("league.codes.new_code", side_effect=[first.spectator_code, "ABCDEF", "GHJKMN"]):
            second = Division.objects.create(league=league, level="beginner", kind="men")
        self.assertEqual(second.join_code, "ABCDEF")
        self.assertEqual(len(set(DivisionCode.objects.values_list("value", flat=True))), 4)
