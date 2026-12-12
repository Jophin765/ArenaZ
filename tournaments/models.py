import json

from django.contrib.auth.models import User
from django.db import models

from teams.models import Game, Player, Team


class TournamentQuerySet(models.QuerySet):
    def public(self):
        return self.filter(is_demonstration=False)


class Tournament(models.Model):
    DRAFT = 'draft'
    REGISTRATION_OPEN = 'registration_open'
    REGISTRATION_CLOSED = 'registration_closed'
    ONGOING = 'ongoing'
    COMPLETED = 'completed'
    STATUS_CHOICES = [
        (DRAFT, 'Draft'),
        (REGISTRATION_OPEN, 'Registration Open'),
        (REGISTRATION_CLOSED, 'Registration Closed'),
        (ONGOING, 'Ongoing'),
        (COMPLETED, 'Completed'),
    ]

    FREE = 'free'
    PAID = 'paid'
    MEMBERSHIP_CHOICES = [
        (FREE, 'Free membership'),
        (PAID, 'Paid membership'),
    ]

    name = models.CharField(max_length=150)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='tournaments')
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tournaments')
    maximum_teams = models.PositiveIntegerField(default=8)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=DRAFT)
    membership = models.CharField(max_length=10, choices=MEMBERSHIP_CHOICES, default=FREE)
    is_demonstration = models.BooleanField(
        default=False,
        help_text='Marks a tournament whose results are simulated for demonstration.',
    )
    champion = models.ForeignKey(
        Team,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='championships',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = TournamentQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def approved_registrations(self):
        return self.registrations.filter(status=Registration.APPROVED)

    @property
    def approved_count(self):
        return self.registrations.filter(status=Registration.APPROVED).count()

    @property
    def is_full(self):
        return self.approved_count >= self.maximum_teams

    @property
    def has_bracket(self):
        return self.matches.exists()

    @property
    def can_delete(self):
        return not self.has_bracket and self.status in (self.DRAFT, self.REGISTRATION_OPEN, self.REGISTRATION_CLOSED)

    @property
    def is_individual(self):
        return self.game.team_size == 1

    @property
    def is_free(self):
        return self.membership == self.FREE

    @property
    def format_label(self):
        if self.is_individual:
            return 'Individual 1v1 single elimination'
        return f'{self.game.team_size}v{self.game.team_size} team single elimination'


class Registration(models.Model):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (APPROVED, 'Approved'),
        (REJECTED, 'Rejected'),
    ]

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='registrations')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['registered_at']
        constraints = [
            models.UniqueConstraint(
                fields=['tournament', 'team'],
                name='unique_registration_per_tournament',
            ),
        ]

    def __str__(self):
        return f'{self.team} in {self.tournament}'


class Match(models.Model):
    PENDING = 'pending'
    READY = 'ready'
    STARTED = 'started'
    BYE = 'bye'
    COMPLETED = 'completed'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (READY, 'Ready'),
        (STARTED, 'In progress'),
        (BYE, 'Bye'),
        (COMPLETED, 'Completed'),
    ]

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='matches')
    round_number = models.PositiveIntegerField()
    match_number = models.PositiveIntegerField()
    team_a = models.ForeignKey(
        Team,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='matches_as_team_a',
    )
    team_b = models.ForeignKey(
        Team,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='matches_as_team_b',
    )
    winner = models.ForeignKey(
        Team,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='matches_won',
    )
    score_a = models.PositiveIntegerField(null=True, blank=True)
    score_b = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    tiebreak_note = models.CharField(max_length=200, blank=True)
    lineup_a = models.TextField(blank=True)
    lineup_b = models.TextField(blank=True)

    class Meta:
        ordering = ['round_number', 'match_number']
        constraints = [
            models.UniqueConstraint(
                fields=['tournament', 'round_number', 'match_number'],
                name='unique_match_position_per_tournament',
            ),
        ]

    def __str__(self):
        return f'{self.tournament} round {self.round_number} match {self.match_number}'

    @property
    def lineup_a_names(self):
        return self._read_lineup(self.lineup_a)

    @property
    def lineup_b_names(self):
        return self._read_lineup(self.lineup_b)

    @staticmethod
    def _read_lineup(value):
        if not value:
            return []
        try:
            names = json.loads(value)
        except ValueError:
            return []
        if not isinstance(names, list):
            return []
        return names

    def involves(self, team):
        return self.team_a_id == team.pk or self.team_b_id == team.pk

    def has_lineup_snapshot(self):
        return bool(self.lineup_a or self.lineup_b)


class Substitution(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='substitutions')
    match = models.ForeignKey(
        Match,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='substitutions',
    )
    player_out = models.ForeignKey(
        Player,
        on_delete=models.SET_NULL,
        null=True,
        related_name='substitutions_out',
    )
    player_in = models.ForeignKey(
        Player,
        on_delete=models.SET_NULL,
        null=True,
        related_name='substitutions_in',
    )
    requested_by = models.ForeignKey(
        User,
        null=True,
        on_delete=models.SET_NULL,
        related_name='substitutions_requested',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.team} substitution'
