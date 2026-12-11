from django.contrib.auth.models import User
from django.db import models

from teams.models import Game, Team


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

    name = models.CharField(max_length=150)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='tournaments')
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tournaments')
    maximum_teams = models.PositiveIntegerField(default=8)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=DRAFT)
    champion = models.ForeignKey(
        Team,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='championships',
    )
    created_at = models.DateTimeField(auto_now_add=True)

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
    BYE = 'bye'
    COMPLETED = 'completed'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (READY, 'Ready'),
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
