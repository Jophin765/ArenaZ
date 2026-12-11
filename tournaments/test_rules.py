from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from teams.models import Game, Player, Team

from .bracket import generate_bracket, record_result
from .forms import TournamentForm
from .models import Match, Registration, Tournament


def create_organizer(username='organizer'):
    user = User.objects.create_user(username=username, password='simplepass')
    user.profile.role = Profile.ORGANIZER
    user.profile.save()
    return user


def create_team(game, name, captain=None):
    if captain is None:
        captain = User.objects.create_user(username=f'cap_{name}', password='simplepass')
    team = Team.objects.create(name=name, game=game, captain=captain)
    for index in range(game.team_size):
        Player.objects.create(team=team, in_game_name=f'{name}{index}')
    return team


def approve(tournament, team):
    return Registration.objects.create(
        tournament=tournament,
        team=team,
        status=Registration.APPROVED,
    )


class CapacityTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=8,
        )

    def test_form_rejects_capacity_below_approved_teams(self):
        for index in range(3):
            approve(self.tournament, create_team(self.game, f'Team{index}'))
        form = TournamentForm(
            {'name': 'Cup', 'game': self.game.pk, 'maximum_teams': 2},
            instance=self.tournament,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('maximum_teams', form.errors)

    def test_form_accepts_capacity_above_approved_teams(self):
        approve(self.tournament, create_team(self.game, 'Team'))
        form = TournamentForm(
            {'name': 'Cup', 'game': self.game.pk, 'maximum_teams': 32},
            instance=self.tournament,
        )
        self.assertTrue(form.is_valid())

    def test_owner_can_change_capacity_through_page(self):
        approve(self.tournament, create_team(self.game, 'Team'))
        self.client.login(username='organizer', password='simplepass')
        response = self.client.post(
            reverse('tournament_edit', args=[self.tournament.pk]),
            {'name': 'Cup', 'game': self.game.pk, 'maximum_teams': 16},
        )
        self.assertEqual(response.status_code, 302)
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.maximum_teams, 16)

    def test_registered_teams_stay_after_capacity_reduction_attempt(self):
        team = create_team(self.game, 'Team')
        approve(self.tournament, team)
        approve(self.tournament, create_team(self.game, 'Second'))
        self.client.login(username='organizer', password='simplepass')
        self.client.post(
            reverse('tournament_edit', args=[self.tournament.pk]),
            {'name': 'Cup', 'game': self.game.pk, 'maximum_teams': 1},
        )
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.maximum_teams, 8)
        self.assertEqual(self.tournament.registrations.count(), 2)


class EarlyRegistrationCloseTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=8,
            status=Tournament.REGISTRATION_OPEN,
        )
        self.teams = [create_team(self.game, f'Team{index}') for index in range(5)]
        for team in self.teams:
            approve(self.tournament, team)

    def test_close_registration_keeps_teams_and_uses_closed_status(self):
        self.client.login(username='organizer', password='simplepass')
        self.client.post(reverse('close_registration', args=[self.tournament.pk]))
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.REGISTRATION_CLOSED)
        self.assertEqual(self.tournament.approved_count, 5)

    def test_bracket_starts_with_five_teams_after_early_close(self):
        self.client.login(username='organizer', password='simplepass')
        self.client.post(reverse('close_registration', args=[self.tournament.pk]))
        self.client.post(reverse('generate_bracket', args=[self.tournament.pk]))
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.ONGOING)
        self.assertEqual(self.tournament.matches.count(), 7)
        self.assertEqual(self.tournament.matches.filter(status=Match.BYE).count(), 3)
        self.assertEqual(self.tournament.approved_count, 5)

    def test_closed_registration_blocks_new_entries(self):
        self.tournament.status = Tournament.REGISTRATION_CLOSED
        self.tournament.save()
        captain = User.objects.create_user(username='late', password='simplepass')
        late_team = create_team(self.game, 'Late', captain)
        self.client.login(username='late', password='simplepass')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': late_team.pk},
        )
        self.assertFalse(Registration.objects.filter(team=late_team).exists())


class TieBreakTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=4,
        )
        self.teams = [create_team(self.game, f'Team{index}') for index in range(4)]
        for team in self.teams:
            approve(self.tournament, team)
        generate_bracket(self.tournament)

    def get_match(self, round_number, match_number):
        return Match.objects.get(
            tournament=self.tournament,
            round_number=round_number,
            match_number=match_number,
        )

    def test_tie_uses_earlier_match_points(self):
        first = self.get_match(1, 1)
        record_result(first, 10, 5)
        second = self.get_match(1, 2)
        record_result(second, 6, 4)
        final = self.get_match(2, 1)
        self.assertEqual(final.team_a, first.winner)
        self.assertEqual(final.team_b, second.winner)
        record_result(final, 8, 8)
        final.refresh_from_db()
        self.assertEqual(final.winner, first.winner)
        self.assertIn('Earlier match points decided it: 10-6', final.tiebreak_note)

    def test_equal_earlier_points_need_organizer_choice(self):
        first = self.get_match(1, 1)
        record_result(first, 10, 5)
        second = self.get_match(1, 2)
        record_result(second, 10, 5)
        final = self.get_match(2, 1)
        with self.assertRaises(ValueError):
            record_result(final, 8, 8)
        final.refresh_from_db()
        self.assertEqual(final.status, Match.READY)
        record_result(final, 8, 8, tiebreak_team=final.team_b, tiebreak_note='Coin call by organizer')
        final.refresh_from_db()
        self.assertEqual(final.winner, final.team_b)
        self.assertEqual(final.tiebreak_note, 'Coin call by organizer')
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.champion, final.team_b)
        response = self.client.get(reverse('bracket', args=[self.tournament.pk]))
        self.assertContains(response, 'Coin call by organizer')

    def test_result_page_accepts_organizer_tiebreak(self):
        first = self.get_match(1, 1)
        record_result(first, 10, 5)
        second = self.get_match(1, 2)
        record_result(second, 10, 5)
        final = self.get_match(2, 1)
        self.client.login(username='organizer', password='simplepass')
        response = self.client.post(
            reverse('enter_result', args=[final.pk]),
            {
                'score_a': 8,
                'score_b': 8,
                'tiebreak': str(final.team_a.pk),
                'tiebreak_note': 'Organizer ruling',
            },
        )
        self.assertEqual(response.status_code, 302)
        final.refresh_from_db()
        self.assertEqual(final.status, Match.COMPLETED)
        self.assertEqual(final.winner, final.team_a)

    def test_tiebreak_rejected_when_scores_differ(self):
        match = self.get_match(1, 1)
        self.client.login(username='organizer', password='simplepass')
        response = self.client.post(
            reverse('enter_result', args=[match.pk]),
            {'score_a': 9, 'score_b': 2, 'tiebreak': str(match.team_b.pk)},
        )
        self.assertEqual(response.status_code, 200)
        match.refresh_from_db()
        self.assertEqual(match.status, Match.READY)


class OrganizerCreateTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()

    def test_dashboard_shows_create_action(self):
        self.client.login(username='organizer', password='simplepass')
        response = self.client.get(reverse('organizer_dashboard'))
        self.assertContains(response, 'Create tournament')

    def test_organizer_creates_tournament_from_the_website(self):
        self.client.login(username='organizer', password='simplepass')
        response = self.client.post(
            reverse('tournament_create'),
            {'name': 'New Cup', 'game': self.game.pk, 'maximum_teams': 16},
        )
        self.assertEqual(response.status_code, 302)
        tournament = Tournament.objects.get(name='New Cup')
        self.assertEqual(tournament.organizer, self.organizer)
        self.assertEqual(tournament.status, Tournament.DRAFT)
        self.assertEqual(tournament.maximum_teams, 16)


class PermissionTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.other = create_organizer('other')
        self.tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=4,
        )

    def test_captain_cannot_change_capacity(self):
        captain = User.objects.create_user(username='captain', password='simplepass')
        self.client.login(username='captain', password='simplepass')
        response = self.client.post(
            reverse('tournament_edit', args=[self.tournament.pk]),
            {'name': 'Hack', 'game': self.game.pk, 'maximum_teams': 4},
        )
        self.assertEqual(response.status_code, 403)

    def test_other_organizer_cannot_close_registration(self):
        self.tournament.status = Tournament.REGISTRATION_OPEN
        self.tournament.save()
        self.client.login(username='other', password='simplepass')
        response = self.client.post(reverse('close_registration', args=[self.tournament.pk]))
        self.assertEqual(response.status_code, 403)
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.REGISTRATION_OPEN)
