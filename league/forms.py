from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.forms import formset_factory

from .models import Division, League


class LeagueForm(forms.ModelForm):
    class Meta:
        model = League
        fields = ["name", "start_date", "format", "num_sessions", "time_note", "courts", "score_target", "score_lock_days"]
        widgets = {"start_date": forms.DateInput(attrs={"type": "date"})}
        labels = {"num_sessions": "Number of sessions", "time_note": "Day and time note", "courts": "Available courts"}


class DivisionForm(forms.Form):
    level = forms.ChoiceField(choices=Division.Level.choices)
    kind = forms.ChoiceField(choices=Division.Kind.choices)
    courts_allowed = forms.IntegerField(min_value=1, max_value=8, label="Courts for this division")
    games_per_session = forms.CharField(label="Games per session", help_text="One count for every session, or a comma-separated list. For scramble, enter rounds.")

    def __init__(self, *args, league, **kwargs):
        super().__init__(*args, **kwargs)
        self.league = league

    def clean_courts_allowed(self):
        value = self.cleaned_data["courts_allowed"]
        if value > self.league.courts:
            raise ValidationError(f"This league has {self.league.courts} courts.")
        return value

    def clean_games_per_session(self):
        try:
            values = [int(v) for v in self.cleaned_data["games_per_session"].split(",")]
        except ValueError:
            raise ValidationError("Enter positive whole numbers.")
        if len(values) == 1:
            values *= self.league.num_sessions
        if len(values) != self.league.num_sessions or min(values) <= 0:
            raise ValidationError(f"Enter one positive number or {self.league.num_sessions} session counts.")
        return values


class DistinctDivisions(forms.BaseFormSet):
    def clean(self):
        if any(self.errors):
            return
        seen = set()
        for form in self.forms:
            if form.cleaned_data:
                pair = (form.cleaned_data["level"], form.cleaned_data["kind"])
                if pair in seen:
                    raise ValidationError("Each division needs a different level or kind.")
                seen.add(pair)


DivisionForms = formset_factory(DivisionForm, formset=DistinctDivisions, extra=0, min_num=1,
                                validate_min=True, max_num=12, validate_max=True)


class RosterForm(forms.Form):
    names = forms.CharField(widget=forms.Textarea(attrs={"rows": 6}), strip=True)

    def __init__(self, *args, division, adding=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.division, self.adding = division, adding
        field = self.fields["names"]
        field.label = "Player names" if division.kind == "scramble" else "Team pairs"
        field.help_text = "One player per line." if division.kind == "scramble" else "One team per line, as Name A / Name B."
        if division.kind == "mixed":
            field.help_text += " Pair one man and one woman. Optionally mark names with [M] or [W]."

    def clean_names(self):
        groups = []
        seen = {n.casefold() for n in self.division.players.values_list("name", flat=True)} if self.adding else set()
        for line in self.cleaned_data["names"].splitlines():
            if not line.strip():
                continue
            members = []
            for raw in line.split("/"):
                name = raw.strip()
                gender = ""
                if name[-3:].upper() in ("[W]", "[M]"):
                    gender, name = name[-2].upper(), name[:-3].strip()
                if not name or len(name) > 100:
                    raise ValidationError("Use names between 1 and 100 characters.")
                if name.casefold() in seen:
                    raise ValidationError(f"Use a distinct display name for {name}.")
                seen.add(name.casefold())
                members.append((name, gender))
            scramble = self.division.kind == "scramble"
            if len(members) != (1 if scramble else 2):
                raise ValidationError(self.fields["names"].help_text)
            genders = [g for _, g in members if g]
            if self.division.kind == "mixed" and len(genders) == 2 and genders[0] == genders[1]:
                raise ValidationError("A mixed pair needs one man and one woman.")
            if self.division.kind in ("men", "women"):
                expected = "M" if self.division.kind == "men" else "W"
                if any(g != expected for g in genders):
                    raise ValidationError("The pair does not match the division.")
            groups.append(members)
        minimum = 1 if self.adding else (4 if self.division.kind == "scramble" else 2)
        if len(groups) < minimum:
            raise ValidationError(f"Enter at least {minimum} roster lines.")
        return groups


class ScoreForm(forms.Form):
    score_a = forms.IntegerField(min_value=0, max_value=2147483647)
    score_b = forms.IntegerField(min_value=0, max_value=2147483647)

    def __init__(self, *args, game, player=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = game.division.league.score_target
        self.fields["score_a"].label = game.side_a
        self.fields["score_b"].label = game.side_b
        if player:
            self.fields["name"] = forms.CharField(max_length=100, label="Entered by")

    def clean(self):
        data = super().clean()
        a, b = data.get("score_a"), data.get("score_b")
        if a is not None and b is not None:
            if a == b:
                raise ValidationError("A game cannot end in a tie.")
            if max(a, b) < self.target:
                raise ValidationError(f"The winning side needs at least {self.target} points.")
        return data


class StaffForm(forms.Form):
    username = forms.CharField(max_length=150, validators=get_user_model()._meta.get_field("username").validators)
    password = forms.CharField(label="Temporary password", widget=forms.PasswordInput)

    def clean_username(self):
        value = get_user_model().normalize_username(self.cleaned_data["username"])
        if get_user_model().objects.filter(username=value).exists():
            raise ValidationError("That username is already in use.")
        return value

    def clean_password(self):
        value = self.cleaned_data["password"]
        password_validation.validate_password(value, user=get_user_model()(username=self.cleaned_data.get("username", "")))
        return value
