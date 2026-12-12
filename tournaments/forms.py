from django import forms

from teams.models import Team

from .models import Registration, Tournament


class TournamentForm(forms.ModelForm):
    class Meta:
        model = Tournament
        fields = ('name', 'game', 'maximum_teams', 'membership')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['membership'].required = False

    def clean_membership(self):
        return self.cleaned_data.get('membership') or Tournament.FREE

    def clean_maximum_teams(self):
        value = self.cleaned_data['maximum_teams']
        if value < 2:
            raise forms.ValidationError('A tournament needs at least two teams.')
        if value > 128:
            raise forms.ValidationError('The capacity cannot be higher than 128 teams.')
        if self.instance.pk:
            approved = self.instance.registrations.filter(status=Registration.APPROVED).count()
            if value < approved:
                raise forms.ValidationError(
                    f'{approved} teams are approved. The capacity cannot go below that number.',
                )
        return value

    def clean(self):
        cleaned_data = super().clean()
        game = cleaned_data.get('game')
        if self.instance.pk and game and game != self.instance.game:
            if self.instance.registrations.exists():
                raise forms.ValidationError('You cannot change the game after teams registered.')
        return cleaned_data


class RegistrationForm(forms.Form):
    team = forms.ModelChoiceField(queryset=Team.objects.none())

    def __init__(self, *args, teams=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teams is not None:
            self.fields['team'].queryset = teams


class SubstitutionForm(forms.Form):
    player_in = forms.ModelChoiceField(queryset=None, label='Substitute')
    player_out = forms.ModelChoiceField(queryset=None, label='Starting player to replace')

    def __init__(self, *args, team=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.team = team
        if team is None:
            return
        self.fields['player_in'].queryset = team.players.filter(is_substitute=True)
        starters = team.players.filter(is_substitute=False).exclude(linked_user_id=team.captain_id)
        self.fields['player_out'].queryset = starters


class MatchResultForm(forms.Form):
    score_a = forms.IntegerField(min_value=0)
    score_b = forms.IntegerField(min_value=0)
    tiebreak = forms.ChoiceField(required=False, label='Tie-break winner')
    tiebreak_note = forms.CharField(
        required=False,
        max_length=200,
        label='Tie-break note',
        help_text='Only needed when the scores and the earlier match points are equal.',
    )

    def __init__(self, *args, match=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.match = match
        choices = [('', 'Automatic (earlier match points)')]
        if match and match.team_a and match.team_b:
            choices.append((str(match.team_a.pk), match.team_a.name))
            choices.append((str(match.team_b.pk), match.team_b.name))
        self.fields['tiebreak'].choices = choices

    def clean(self):
        cleaned_data = super().clean()
        score_a = cleaned_data.get('score_a')
        score_b = cleaned_data.get('score_b')
        tiebreak = cleaned_data.get('tiebreak')
        if tiebreak and score_a is not None and score_b is not None and score_a != score_b:
            raise forms.ValidationError('A tie-break winner is used only when the scores are equal.')
        return cleaned_data

    def tiebreak_team(self):
        value = self.cleaned_data.get('tiebreak')
        if not value or self.match is None:
            return None
        teams = [self.match.team_a, self.match.team_b]
        for team in teams:
            if team is not None and str(team.pk) == value:
                return team
        return None
