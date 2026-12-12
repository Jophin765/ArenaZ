from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q


GAME_ART = {
    'valorant': 'images/games/valorant.jpg',
    'pubg': 'images/games/pubg.jpg',
    'call of duty': 'images/games/call-of-duty.jpg',
    'league of legends': 'images/games/league-of-legends.jpg',
    'apex legends': 'images/games/apex-legends.jpg',
    'counter-strike 2': 'images/games/counter-strike-2.jpg',
    'counter strike 2': 'images/games/counter-strike-2.jpg',
    'cs2': 'images/games/counter-strike-2.jpg',
    'dota 2': 'images/games/dota-2.jpg',
    'dota2': 'images/games/dota-2.jpg',
    'rocket league': 'images/games/rocket-league.jpg',
    'overwatch': 'images/games/overwatch.jpg',
    'street fighter': 'images/games/street-fighter.jpg',
}

GAME_ORDER = [
    'valorant',
    'pubg',
    'call of duty',
    'league of legends',
    'apex legends',
    'counter-strike 2',
    'dota 2',
    'rocket league',
    'overwatch',
    'street fighter',
]


def game_order_key(name):
    key = name.strip().lower()
    if key in GAME_ORDER:
        return GAME_ORDER.index(key), key
    return len(GAME_ORDER), key


class Game(models.Model):
    name = models.CharField(max_length=100, unique=True)
    team_size = models.PositiveIntegerField(default=5)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def art(self):
        return GAME_ART.get(self.name.strip().lower(), '')

    @property
    def is_individual(self):
        return self.team_size == 1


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

    @property
    def starting_players(self):
        return self.players.filter(is_substitute=False)

    @property
    def starting_count(self):
        return self.players.filter(is_substitute=False).count()

    @property
    def substitute_players(self):
        return self.players.filter(is_substitute=True)

    @property
    def substitute_count(self):
        return self.players.filter(is_substitute=True).count()

    @property
    def captain_display_name(self):
        return self.captain.get_full_name() or self.captain.username

    @property
    def captain_player(self):
        return self.players.filter(linked_user_id=self.captain_id).first()

    @property
    def has_captain_in_lineup(self):
        return self.captain_player is not None

    @property
    def display_name(self):
        if self.game.is_individual:
            return self.name
        return self.captain_display_name

    @property
    def roster_label(self):
        if self.game.is_individual:
            return 'Player'
        return 'Captain'

    def is_eligible(self):
        if self.substitute_count > 1:
            return False
        return self.starting_count == self.game.team_size

    def is_full(self):
        return (
            self.starting_count >= self.game.team_size
            and self.substitute_count >= 1
        )

    def add_captain_player(self):
        name = self.captain_display_name
        if not name:
            return None
        existing = self.players.filter(linked_user_id=self.captain_id).first()
        if existing is not None:
            return existing
        if self.players.filter(in_game_name__iexact=name).exists():
            return None
        return Player.objects.create(
            team=self,
            in_game_name=name,
            linked_user=self.captain,
        )


class Player(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='players')
    in_game_name = models.CharField(max_length=100)
    is_substitute = models.BooleanField(default=False)
    linked_user = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='player_entries',
    )

    class Meta:
        ordering = ['is_substitute', 'in_game_name']
        constraints = [
            models.UniqueConstraint(fields=['team', 'in_game_name'], name='unique_player_name_per_team'),
            models.UniqueConstraint(
                fields=['team'],
                condition=Q(is_substitute=True),
                name='one_substitute_per_team',
            ),
            models.UniqueConstraint(
                fields=['team', 'linked_user'],
                condition=Q(linked_user__isnull=False),
                name='one_user_entry_per_team',
            ),
        ]

    def __str__(self):
        return self.in_game_name

    @property
    def is_captain(self):
        return self.linked_user_id is not None and self.linked_user_id == self.team.captain_id
