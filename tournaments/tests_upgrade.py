from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from accounts.seed_data import TEAM_SEED
from teams.models import Game, Player, Team

from .bracket import generate_bracket, record_result
from .models import Match, Registration, Substitution, Tournament


def make_captain(username, display_name=''):
    return User.objects.create_user(username=username, password='StrongPass123', first_name=display_name)


def make_organizer(username='organizer'):
    user = User.objects.create_user(username=username, password='StrongPass123')
    user.profile.role = Profile.ORGANIZER
    user.profile.save()
    return user


def make_team(captain, game, name, starters, substitutes=()):
    team = Team.objects.create(name=name, game=game, captain=captain)
    Player.objects.create(team=team, in_game_name=captain.get_full_name() or name, linked_user=captain)
    for index in range(starters):
        Player.objects.create(team=team, in_game_name=f'{name} Starter {index}')
    for index, _ in enumerate(substitutes):
        Player.objects.create(team=team, in_game_name=f'{name} Sub {index}', is_substitute=True)
    return team


class RosterTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Overwatch Test', team_size=5)
        self.captain = make_captain('captain', 'Eren Yeager')

    def test_captain_takes_one_starting_slot_and_no_duplicate(self):
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(reverse('team_create'), {'name': 'Alpha', 'game': self.game.pk})
        team = Team.objects.get(name='Alpha')
        self.assertEqual(team.starting_count, 1)
        self.assertEqual(team.players.filter(linked_user=self.captain).count(), 1)
        self.assertEqual(team.captain_player.in_game_name, 'Eren Yeager')

    def test_only_one_substitute_is_allowed(self):
        team = make_team(self.captain, self.game, 'Alpha', 4, substitutes=['One'])
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('player_add', args=[team.pk]),
            {'in_game_name': 'Second Sub', 'is_substitute': 'on'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(team.substitute_count, 1)

    def test_substitute_does_not_count_in_starting_lineup(self):
        team = make_team(self.captain, self.game, 'Alpha', 4, substitutes=['One'])
        self.assertTrue(team.is_eligible())
        self.assertEqual(team.starting_count, 5)
        self.assertEqual(team.player_count, 6)

    def test_incomplete_team_cannot_register(self):
        game = Game.objects.create(name='PUBG Test', team_size=4)
        team = make_team(self.captain, game, 'Short', 2)
        self.assertFalse(team.is_eligible())

    def test_captain_player_cannot_be_removed(self):
        team = make_team(self.captain, self.game, 'Alpha', 4)
        captain_player = team.captain_player
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(reverse('player_delete', args=[captain_player.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Player.objects.filter(pk=captain_player.pk).exists())


class SubstitutionTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Overwatch Test', team_size=2)
        self.organizer = make_organizer()
        self.captain = make_captain('captain', 'Captain One')
        self.other_captain = make_captain('other', 'Captain Two')
        self.team = make_team(self.captain, self.game, 'Alpha', 1, substitutes=['Bench'])
        self.enemy = make_team(self.other_captain, self.game, 'Beta', 2)
        self.tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=4,
            status=Tournament.REGISTRATION_CLOSED,
        )
        for team in (self.team, self.enemy):
            Registration.objects.create(
                tournament=self.tournament,
                team=team,
                status=Registration.APPROVED,
            )
        generate_bracket(self.tournament)
        self.match = self.tournament.matches.filter(status=Match.READY).first()

    def test_substitution_before_start_swaps_players(self):
        starter = self.team.starting_players.exclude(linked_user=self.captain).first()
        bench = self.team.substitute_players.first()
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('substitution_request', args=[self.team.pk, self.match.pk]),
            {'player_out': starter.pk, 'player_in': bench.pk},
        )
        self.assertEqual(response.status_code, 302)
        starter.refresh_from_db()
        bench.refresh_from_db()
        self.assertTrue(starter.is_substitute)
        self.assertFalse(bench.is_substitute)
        self.assertEqual(Substitution.objects.filter(team=self.team, match=self.match).count(), 1)

    def test_substitution_is_blocked_after_match_start(self):
        self.client.login(username='organizer', password='StrongPass123')
        self.client.post(reverse('start_match', args=[self.match.pk]))
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.STARTED)
        self.assertTrue(self.match.lineup_a or self.match.lineup_b)
        starter = self.team.starting_players.exclude(linked_user=self.captain).first()
        bench = self.team.substitute_players.first()
        if starter is None:
            starter = self.team.starting_players.first()
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('substitution_request', args=[self.team.pk, self.match.pk]),
            {'player_out': starter.pk, 'player_in': bench.pk},
        )
        self.assertEqual(Substitution.objects.count(), 0)

    def test_other_captain_cannot_substitute(self):
        self.client.login(username='other', password='StrongPass123')
        response = self.client.post(
            reverse('substitution_request', args=[self.team.pk, self.match.pk]),
            {},
        )
        self.assertEqual(response.status_code, 403)

    def test_captain_cannot_be_benched(self):
        bench = self.team.substitute_players.first()
        captain_player = self.team.captain_player
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('substitution_request', args=[self.team.pk, self.match.pk]),
            {'player_out': captain_player.pk, 'player_in': bench.pk},
        )
        self.assertEqual(Substitution.objects.count(), 0)


class SignupTests(TestCase):
    def test_display_name_with_unicode_and_punctuation(self):
        response = self.client.post(
            reverse('signup'),
            {
                'display_name': "Jean-Luc O'Connor Übel",
                'username': 'ubel',
                'email': 'ubel@example.com',
                'password1': 'ubel2026',
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='ubel')
        self.assertEqual(user.get_full_name(), "Jean-Luc O'Connor Übel")

    def test_confirm_password_is_not_required(self):
        response = self.client.post(
            reverse('signup'),
            {
                'display_name': 'Levi Ackerman',
                'username': 'levi',
                'email': 'levi@example.com',
                'password1': 'levi2026',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.get(username='levi').check_password('levi2026'))

    def test_invalid_characters_are_rejected(self):
        response = self.client.post(
            reverse('signup'),
            {
                'display_name': '<script>alert(1)</script>',
                'username': 'badname',
                'email': 'bad@example.com',
                'password1': 'bad2026',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='badname').exists())


class DemonstrationTournamentTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Overwatch Test', team_size=2)
        self.organizer = make_organizer()
        self.tournament = Tournament.objects.create(
            name='Overwatch Demo',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=4,
            status=Tournament.REGISTRATION_CLOSED,
            is_demonstration=True,
            membership=Tournament.FREE,
        )
        for index in range(4):
            captain = make_captain(f'cap{index}')
            team = make_team(captain, self.game, f'Team {index}', 2)
            Registration.objects.create(
                tournament=self.tournament,
                team=team,
                status=Registration.APPROVED,
            )
        generate_bracket(self.tournament)

    def test_demonstration_is_hidden_from_every_page(self):
        viewers = (None, User.objects.create_user(username='viewer', password='StrongPass123'))
        for user in viewers:
            if user is not None:
                self.client.force_login(user)
            for name in ('tournament_list', 'champion_archive', 'home'):
                response = self.client.get(reverse(name))
                self.assertNotContains(response, 'Overwatch Demo')
            for name in ('tournament_detail', 'bracket', 'standings'):
                response = self.client.get(reverse(name, args=[self.tournament.pk]))
                self.assertEqual(response.status_code, 404)
            self.client.logout()

    def test_organizer_cannot_open_the_demonstration(self):
        self.client.force_login(self.organizer)
        response = self.client.get(reverse('tournament_list'))
        self.assertNotContains(response, 'Overwatch Demo')
        response = self.client.get(reverse('organizer_dashboard'))
        self.assertNotContains(response, 'Overwatch Demo')
        for name in ('tournament_detail', 'bracket', 'standings'):
            response = self.client.get(reverse(name, args=[self.tournament.pk]))
            self.assertEqual(response.status_code, 404)

    def test_results_are_stored_and_do_not_change(self):
        match = self.tournament.matches.filter(status=Match.READY).first()
        record_result(match, 3, 1)
        first = Match.objects.get(pk=match.pk)
        self.client.get(reverse('bracket', args=[self.tournament.pk]))
        second = Match.objects.get(pk=match.pk)
        self.assertEqual(first.winner_id, second.winner_id)
        self.assertEqual(first.score_a, second.score_a)

    def test_start_match_blocks_a_second_start(self):
        self.tournament.is_demonstration = False
        self.tournament.save(update_fields=['is_demonstration'])
        match = self.tournament.matches.filter(status=Match.READY).first()
        self.client.login(username='organizer', password='StrongPass123')
        self.client.post(reverse('start_match', args=[match.pk]))
        self.client.post(reverse('start_match', args=[match.pk]))
        match.refresh_from_db()
        self.assertEqual(match.status, Match.STARTED)


class SeedCommandTests(TestCase):
    def test_seed_command_is_idempotent(self):
        call_command('seed_arenaz', verbosity=0)
        counts = (
            User.objects.count(),
            Team.objects.count(),
            Player.objects.count(),
            Registration.objects.count(),
            Match.objects.count(),
        )
        call_command('seed_arenaz', verbosity=0)
        self.assertEqual(
            counts,
            (
                User.objects.count(),
                Team.objects.count(),
                Player.objects.count(),
                Registration.objects.count(),
                Match.objects.count(),
            ),
        )
        self.assertEqual(Team.objects.filter(name='ATTACK ON TITAN').count(), 1)
        overwatch = Tournament.objects.get(name='OVERWATCH ARENAZ FREE MEMBERSHIP TOURNAMENT')
        self.assertEqual(overwatch.status, Tournament.COMPLETED)
        self.assertTrue(overwatch.champion is not None)
        self.assertEqual(overwatch.matches.filter(winner__isnull=True).count(), 0)
        eligible = [team for team in Team.objects.filter(game__name='Overwatch') if team.is_eligible()]
        self.assertEqual(overwatch.approved_count, len(eligible))
        self.assertEqual(len(TEAM_SEED), 14)
