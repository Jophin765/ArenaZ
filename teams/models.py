from django.contrib.auth.models import User
from django.db import models


class Game(models.Model):
    name = models.CharField(max_length=100, unique=True)
    team_size = models.PositiveIntegerField(default=5)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def art(self):
        name = self.name.lower()
        if 'valorant' in name:
            return 'images/games/valorant.jpg'
        if 'pubg' in name:
            return 'images/games/pubg.png'
        if 'call of duty' in name or 'warzone' in name:
            return 'images/games/call-of-duty.png'
        if 'league of legends' in name:
            return 'images/games/league-of-legends.png'
        return ''


class Team(models.Model):
    name = models.CharField(max_length=100)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='teams')
    captain = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teams')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['name', 'game'], name='unique_team_name_per_game'),
        ]

    def __str__(self):
        return self.name

    @property
    def player_count(self):
        return self.players.count()

    def is_eligible(self):
        return self.player_count == self.game.team_size

    def is_full(self):
        return self.player_count >= self.game.team_size


class Player(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='players')
    in_game_name = models.CharField(max_length=100)

    class Meta:
        ordering = ['in_game_name']
        constraints = [
            models.UniqueConstraint(fields=['team', 'in_game_name'], name='unique_player_name_per_team'),
        ]

    def __str__(self):
        return self.in_game_name
