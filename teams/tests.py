from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from tournaments.models import Registration, Tournament

from .forms import PlayerForm
from .models import Game, Player, Team


def create_captain(username):
    return User.objects.create_user(username=username, password='StrongPass123')


class TeamTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.captain = create_captain('captain')
        self.other = create_captain('other')

    def test_captain_creates_team(self):
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('team_create'),
            {'name': 'Alpha', 'game': self.game.pk},
        )
        self.assertEqual(response.status_code, 302)
        team = Team.objects.get(name='Alpha')
        self.assertEqual(team.captain, self.captain)
        self.assertEqual(team.game, self.game)

    def test_duplicate_team_name_in_game_rejected(self):
        Team.objects.create(name='Alpha', game=self.game, captain=self.other)
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('team_create'),
            {'name': 'Alpha', 'game': self.game.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Team.objects.filter(name='Alpha').count(), 1)

    def test_captain_edits_own_team(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('team_edit', args=[team.pk]),
            {'name': 'Alpha Prime', 'game': self.game.pk},
        )
        self.assertEqual(response.status_code, 302)
        team.refresh_from_db()
        self.assertEqual(team.name, 'Alpha Prime')

    def test_other_captain_cannot_edit_team(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        self.client.login(username='other', password='StrongPass123')
        response = self.client.post(
            reverse('team_edit', args=[team.pk]),
            {'name': 'Hacked', 'game': self.game.pk},
        )
        self.assertEqual(response.status_code, 403)
        team.refresh_from_db()
        self.assertEqual(team.name, 'Alpha')

    def test_other_captain_cannot_add_player(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        self.client.login(username='other', password='StrongPass123')
        response = self.client.post(
            reverse('player_add', args=[team.pk]),
            {'in_game_name': 'Intruder'},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(team.players.count(), 0)

    def test_player_limit_is_enforced(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        Player.objects.create(team=team, in_game_name='One')
        Player.objects.create(team=team, in_game_name='Two')
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('player_add', args=[team.pk]),
            {'in_game_name': 'Three'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(team.players.count(), 2)

    def test_duplicate_player_name_in_team_rejected(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        Player.objects.create(team=team, in_game_name='Phantom')
        form = PlayerForm({'in_game_name': 'phantom'}, team=team)
        self.assertFalse(form.is_valid())
        self.assertIn('in_game_name', form.errors)

    def test_team_is_eligible_only_with_exact_team_size(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        self.assertFalse(team.is_eligible())
        Player.objects.create(team=team, in_game_name='One')
        self.assertFalse(team.is_eligible())
        Player.objects.create(team=team, in_game_name='Two')
        self.assertTrue(team.is_eligible())

    def test_delete_blocked_for_registered_team(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.other,
            maximum_teams=4,
        )
        Registration.objects.create(tournament=tournament, team=team)
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(reverse('team_delete', args=[team.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Team.objects.filter(pk=team.pk).exists())

    def test_delete_works_for_free_team(self):
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(reverse('team_delete', args=[team.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Team.objects.filter(pk=team.pk).exists())

    def test_all_ten_games_are_available_with_art(self):
        from django.contrib.staticfiles import finders

        expected = {
            'Valorant': 5,
            'PUBG': 4,
            'Call of Duty': 4,
            'League of Legends': 5,
            'Apex Legends': 3,
            'Counter-Strike 2': 5,
            'Dota 2': 5,
            'Rocket League': 3,
            'Overwatch': 5,
            'Street Fighter': 1,
        }
        for name, size in expected.items():
            with self.subTest(name=name):
                game = Game.objects.get(name=name)
                self.assertEqual(game.team_size, size)
                self.assertTrue(game.art)
                self.assertIsNotNone(finders.find(game.art))

    def test_captain_cannot_change_game_with_players(self):
        second_game = Game.objects.create(name='CS2', team_size=2)
        team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        Player.objects.create(team=team, in_game_name='One')
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('team_edit', args=[team.pk]),
            {'name': 'Alpha', 'game': second_game.pk},
        )
        self.assertEqual(response.status_code, 200)
        team.refresh_from_db()
        self.assertEqual(team.game, self.game)
