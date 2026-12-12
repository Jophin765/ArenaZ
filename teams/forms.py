from django import forms

from .models import Player, Team


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ('name', 'game')

    def clean(self):
        cleaned_data = super().clean()
        game = cleaned_data.get('game')
        if self.instance.pk and game and game != self.instance.game:
            if self.instance.players.exists():
                raise forms.ValidationError('You cannot change the game of a team that has players.')
        return cleaned_data


class PlayerForm(forms.ModelForm):
    class Meta:
        model = Player
        fields = ('in_game_name', 'is_substitute')
        labels = {
            'is_substitute': 'Substitute',
        }
        help_texts = {
            'is_substitute': 'A substitute waits in the fifth slot and does not count in the starting lineup.',
        }

    def __init__(self, *args, team=None, **kwargs):
        self.team = team
        super().__init__(*args, **kwargs)

    def clean_in_game_name(self):
        name = self.cleaned_data['in_game_name'].strip()
        if not name:
            raise forms.ValidationError('Enter a player name.')
        others = Player.objects.filter(team=self.team, in_game_name__iexact=name)
        if self.instance.pk:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError('This player name is already used in the team.')
        return name

    def clean(self):
        cleaned_data = super().clean()
        team = self.team
        if team is None:
            return cleaned_data
        is_substitute = cleaned_data.get('is_substitute', False)
        others = team.players.all()
        if self.instance.pk:
            others = others.exclude(pk=self.instance.pk)
        if is_substitute:
            if self.instance.pk and self.instance.linked_user_id == team.captain_id:
                raise forms.ValidationError('The captain must stay in the starting lineup.')
            if others.filter(is_substitute=True).exists():
                raise forms.ValidationError('This team already has a substitute.')
        else:
            if others.filter(is_substitute=False).count() >= team.game.team_size:
                raise forms.ValidationError(
                    f'This game allows exactly {team.game.team_size} starting players.',
                )
        return cleaned_data
