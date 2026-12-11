import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from league import codes
from league.models import Division, DivisionCode, League
from league.services import generate, record_score, save_roster


class Command(BaseCommand):
    help = "Seed the Waco demo league and print its division codes."

    @transaction.atomic
    def handle(self, *args, **options):
        league, created = League.objects.get_or_create(
            name="Waco Club Series", defaults={"start_date": timezone.localdate(), "time_note": "6:00 PM"})
        if created:
            divisions = [
                ("men", "intermediate", "ACE234", "SEE234", [4]*4,
                 ["Miles Chen / Theo Brooks", "Jude Park / Sam Rivera", "Eli Reed / Ben Carter", "Finn West / Omar Lane"]),
                ("scramble", "beginner", "RAY789", "SEE789", [3]*4,
                 ["Avery Lane", "Quinn Ellis", "Alex Reed", "Charlie Ross", "Jordan Lee", "Casey Park", "Robin Gray"]),
            ]
            for kind, level, join, watch, counts, lines in divisions:
                division = Division.objects.create(league=league, kind=kind, level=level,
                                                   courts_allowed=3, games_per_session=counts)
                for role, value in [("join", join), ("spectator", watch)]:
                    if not DivisionCode.objects.filter(value=value).exists():
                        division.codes.filter(role=role).update(value=value)
                save_roster(division, [[(n.strip(), "") for n in line.split("/")] for line in lines])
            generate(league.pk)
            for division in league.divisions.all():
                for game, losing in zip(division.games.all()[:2], (6, 10)):
                    record_score(game, {"score_a": 11, "score_b": losing}, "Demo scorer")
            league.status = League.Status.SCHEDULED
            league.save(update_fields=["status"])
        elif league.status == League.Status.DRAFT or not league.divisions.exists():
            raise CommandError("A league already uses the demo name. Its records were preserved.")

        for division in league.divisions.all():
            self.stdout.write(f"{division}   Player {codes.display(division.join_code)}   Spectator {codes.display(division.spectator_code)}")
        if settings.DEBUG:
            users = get_user_model().objects
            username = "court-demo"
            if not users.filter(username=username).exists():
                password = secrets.token_urlsafe(18)
                users.create_user(username, password=password, is_staff=True)
                self.stdout.write(f"Local admin: {username}   Password: {password}")
            else:
                self.stdout.write(f"Local admin: {username}   Set a new password with manage.py changepassword {username}")
        else:
            self.stdout.write("Staff sign in uses your configured admin account.")
