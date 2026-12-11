from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from . import codes


class League(models.Model):
    class Format(models.TextChoices):
        SINGLE_DAY = "single_day", "Single day"
        WEEKLY = "weekly", "Weekly"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        FINISHED = "finished", "Finished"

    name = models.CharField(max_length=120)
    start_date = models.DateField()
    format = models.CharField(max_length=10, choices=Format, default=Format.WEEKLY)
    num_sessions = models.PositiveIntegerField(default=4, validators=[MinValueValidator(1)])
    time_note = models.CharField(max_length=100, blank=True)
    courts = models.PositiveSmallIntegerField(default=8, validators=[MinValueValidator(1), MaxValueValidator(8)])
    score_target = models.PositiveSmallIntegerField(default=11, validators=[MinValueValidator(1)])
    score_lock_days = models.PositiveSmallIntegerField(default=7)
    status = models.CharField(max_length=12, choices=Status, default=Status.DRAFT)

    def __str__(self):
        return self.name

    def clean(self):
        if self.format == self.Format.SINGLE_DAY and self.num_sessions != 1:
            raise ValidationError({"num_sessions": "Use one session for a single-day league."})


class Division(models.Model):
    class Level(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    class Kind(models.TextChoices):
        WOMEN = "women", "Women’s"
        MEN = "men", "Men’s"
        MIXED = "mixed", "Mixed"
        SCRAMBLE = "scramble", "Scramble"

    league = models.ForeignKey(League, on_delete=models.CASCADE, related_name="divisions")
    level = models.CharField(max_length=12, choices=Level)
    kind = models.CharField(max_length=10, choices=Kind)
    courts_allowed = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1)])
    # One game count per session (round count for scramble).
    games_per_session = models.JSONField(default=list)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["league", "level", "kind"], name="unique_division")]

    def __str__(self):
        return f"{self.get_kind_display()} {self.get_level_display()}"

    def clean(self):
        if self.league_id and self.courts_allowed and self.courts_allowed > self.league.courts:
            raise ValidationError({"courts_allowed": "Choose a number within the league court limit."})

    @transaction.atomic
    def save(self, *args, **kwargs):
        adding = self._state.adding
        super().save(*args, **kwargs)
        if adding:
            for role in DivisionCode.Role.values:
                self.replace_code(role)

    def replace_code(self, role):
        if role not in DivisionCode.Role.values:
            raise ValueError("Unknown code role")
        for _ in range(8):
            try:
                with transaction.atomic():
                    return self.codes.update_or_create(role=role, defaults={"value": codes.new_code()})[0]
            except IntegrityError:
                continue
        raise RuntimeError("Could not allocate a unique division code")

    @property
    def join_code(self):
        return self.codes.get(role="join").value

    @property
    def spectator_code(self):
        return self.codes.get(role="spectator").value


class DivisionCode(models.Model):
    class Role(models.TextChoices):
        JOIN = "join", "Player"
        SPECTATOR = "spectator", "Spectator"

    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name="codes")
    role = models.CharField(max_length=10, choices=Role)
    value = models.CharField(max_length=6, unique=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["division", "role"], name="one_code_per_role")]

    def __str__(self):
        return codes.display(self.value)


class Player(models.Model):
    class Gender(models.TextChoices):
        WOMAN = "W", "Woman"
        MAN = "M", "Man"

    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name="players")
    name = models.CharField(max_length=100)
    gender = models.CharField(max_length=1, choices=Gender, blank=True)

    def __str__(self):
        return self.name


class Team(models.Model):
    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name="teams")
    player1 = models.ForeignKey(Player, on_delete=models.PROTECT, related_name="teams_first")
    player2 = models.ForeignKey(Player, on_delete=models.PROTECT, related_name="teams_second")

    def clean(self):
        if not all([self.division_id, self.player1_id, self.player2_id]):
            return
        if self.player1_id == self.player2_id or any(p.division_id != self.division_id for p in (self.player1, self.player2)):
            raise ValidationError("Choose two different players from this division.")
        genders = [p.gender for p in (self.player1, self.player2) if p.gender]
        if self.division.kind == Division.Kind.MIXED and len(genders) == 2 and genders[0] == genders[1]:
            raise ValidationError("A mixed team needs one man and one woman.")
        if self.division.kind == Division.Kind.SCRAMBLE:
            raise ValidationError("Scramble uses individual players.")

    def __str__(self):
        return f"{self.player1} / {self.player2}"


class Session(models.Model):
    league = models.ForeignKey(League, on_delete=models.CASCADE, related_name="sessions")
    number = models.PositiveIntegerField()
    date = models.DateField()

    class Meta:
        ordering = ["number"]
        constraints = [models.UniqueConstraint(fields=["league", "number"], name="one_session_number")]

    def __str__(self):
        return f"{self.league} · Session {self.number}"


class Game(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="games")
    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name="games")
    round = models.PositiveIntegerField()
    wave = models.PositiveIntegerField()
    court = models.PositiveSmallIntegerField()
    team_a = models.ForeignKey(Team, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    team_b = models.ForeignKey(Team, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    a1 = models.ForeignKey(Player, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    a2 = models.ForeignKey(Player, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    b1 = models.ForeignKey(Player, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    b2 = models.ForeignKey(Player, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    score_a = models.PositiveIntegerField(null=True, blank=True)
    score_b = models.PositiveIntegerField(null=True, blank=True)
    entered_at = models.DateTimeField(null=True, blank=True)
    entered_by = models.CharField(max_length=180, blank=True)
    locked = models.BooleanField(default=False)

    class Meta:
        ordering = ["session__number", "round", "wave", "court"]
        constraints = [models.UniqueConstraint(fields=["session", "division", "round", "wave", "court"], name="unique_game_slot")]

    @property
    def is_locked(self):
        return self.locked or timezone.localdate() >= self.session.date + timedelta(days=self.division.league.score_lock_days)

    @property
    def side_a(self):
        return str(self.team_a) if self.team_a_id else f"{self.a1} / {self.a2}"

    @property
    def side_b(self):
        return str(self.team_b) if self.team_b_id else f"{self.b1} / {self.b2}"


class ScoreEdit(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="edits")
    old_a = models.PositiveIntegerField(null=True)
    old_b = models.PositiveIntegerField(null=True)
    new_a = models.PositiveIntegerField()
    new_b = models.PositiveIntegerField()
    who = models.CharField(max_length=180)
    when = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-when", "-pk"]
