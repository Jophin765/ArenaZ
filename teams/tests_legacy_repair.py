from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from tournaments.models import Match, Registration, Tournament

from .models import Game, Player, Team

GAME_NAME = 'Valorant Test'


def make_user(username, first='', last=''):
    return User.objects.create_user(
        username=username,
        password='StrongPass123',
        first_name=first,
        last_name=last,
    )


def make_team(captain, name, players, substitutes=(), game=None):
    team = Team.objects.create(name=name, game=game, captain=captain)
    for player_name in players:
        Player.objects.create(team=team, in_game_name=player_name)
    for player_name in substitutes:
        Player.objects.create(team=team, in_game_name=player_name, is_substitute=True)
    return team


class RepairCommandTestCase(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name=GAME_NAME, team_size=5)

    def repair(self, *args):
        output = StringIO()
        call_command(
            'repair_legacy_valorant_teams',
            '--game',
            GAME_NAME,
            *args,
            stdout=output,
        )
        return output.getvalue()


class LinkExistingPlayerTests(RepairCommandTestCase):
    def test_matching_player_is_linked_and_id_is_preserved(self):
        captain = make_user('aizen')
        team = make_team(
            captain,
            'Soul Society',
            ['Aizen', 'Byakuya', 'Chad', 'Ichigo', 'Ulquorria'],
            game=self.game,
        )
        target = team.players.get(in_game_name='Aizen')
        before = team.players.count()
        self.repair()
        target.refresh_from_db()
        self.assertEqual(target.linked_user_id, captain.pk)
        self.assertEqual(team.players.count(), before)
        self.assertEqual(team.captain_player.pk, target.pk)

    def test_display_name_or_username_with_separators_is_matched(self):
        captain = make_user('goku_black')
        team = make_team(
            captain,
            'Gods',
            ['Goku Black', 'Broly', 'Zamasu', 'Kid Buu', 'Black Frieza'],
            game=self.game,
        )
        self.repair()
        self.assertEqual(team.captain_player.in_game_name, 'Goku Black')

    def test_second_run_is_idempotent(self):
        captain = make_user('aizen')
        team = make_team(
            captain,
            'Soul Society',
            ['Aizen', 'Byakuya', 'Chad', 'Ichigo', 'Ulquorria'],
            game=self.game,
        )
        self.repair()
        first = list(team.players.values_list('pk', 'linked_user_id'))
        output = self.repair()
        self.assertEqual(first, list(team.players.values_list('pk', 'linked_user_id')))
        self.assertEqual(team.players.filter(linked_user=captain).count(), 1)
        self.assertIn('ok: 1', output)

    def test_already_correct_team_is_skipped(self):
        captain = make_user('aizen')
        team = make_team(captain, 'Soul Society', ['Aizen', 'Byakuya'], game=self.game)
        player = team.players.get(in_game_name='Aizen')
        player.linked_user = captain
        player.save(update_fields=['linked_user'])
        output = self.repair()
        self.assertIn('already linked', output)
        self.assertEqual(team.players.filter(linked_user=captain).count(), 1)


class CreateCaptainTests(RepairCommandTestCase):
    def test_captain_is_created_when_a_slot_is_free(self):
        captain = make_user('newcap', 'New', 'Captain')
        team = make_team(captain, 'Half Squad', ['One', 'Two', 'Three', 'Four'], game=self.game)
        self.repair()
        team.refresh_from_db()
        created = team.players.get(linked_user=captain)
        self.assertEqual(created.in_game_name, 'New Captain')
        self.assertFalse(created.is_substitute)
        self.assertEqual(team.starting_count, 5)
        self.assertTrue(team.is_eligible())

    def test_captain_is_not_created_when_the_roster_is_full(self):
        captain = make_user('fullcap')
        team = make_team(captain, 'Full Squad', ['One', 'Two', 'Three', 'Four', 'Five'], game=self.game)
        before = list(team.players.values_list('pk', flat=True))
        output = self.repair()
        self.assertIn('SKIP (capacity)', output)
        self.assertEqual(before, list(team.players.values_list('pk', flat=True)))
        self.assertFalse(team.players.filter(linked_user=captain).exists())

    def test_substitutes_are_preserved(self):
        captain = make_user('subcap')
        team = make_team(
            captain,
            'Sub Squad',
            ['One', 'Two', 'Three'],
            substitutes=['Bench'],
            game=self.game,
        )
        subs_before = team.substitute_count
        self.repair()
        team.refresh_from_db()
        self.assertEqual(team.substitute_count, subs_before)
        self.assertEqual(team.players.get(is_substitute=True).in_game_name, 'Bench')
        self.assertEqual(team.starting_count, 4)

    def test_matching_substitute_is_a_conflict(self):
        captain = make_user('benchcap')
        team = make_team(
            captain,
            'Bench Squad',
            ['One', 'Two'],
            substitutes=['benchcap'],
            game=self.game,
        )
        output = self.repair()
        self.assertIn('conflict', output)
        self.assertFalse(team.players.filter(linked_user=captain).exists())


class AmbiguousAndDryRunTests(RepairCommandTestCase):
    def test_ambiguous_candidates_are_not_linked(self):
        captain = make_user('goku_black')
        team = make_team(
            captain,
            'Ambiguous',
            ['Goku Black', 'GokuBlack', 'Broly', 'Zamasu', 'Kid Buu'],
            game=self.game,
        )
        output = self.repair()
        self.assertIn('SKIP (ambiguous)', output)
        self.assertFalse(team.players.filter(linked_user=captain).exists())
        self.assertEqual(team.players.count(), 5)

    def test_dry_run_changes_nothing(self):
        captain = make_user('aizen')
        team = make_team(
            captain,
            'Soul Society',
            ['Aizen', 'Byakuya', 'Chad', 'Ichigo', 'Ulquorria'],
            game=self.game,
        )
        free = make_user('freecap')
        short = make_team(free, 'Short Squad', ['One', 'Two'], game=self.game)
        snapshot = list(Player.objects.order_by('pk').values_list('pk', 'linked_user_id'))
        output = self.repair('--dry-run')
        self.assertIn('DRY RUN', output)
        self.assertIn('LINK player', output)
        self.assertIn('CREATE starter', output)
        self.assertEqual(snapshot, list(Player.objects.order_by('pk').values_list('pk', 'linked_user_id')))
        self.assertFalse(team.players.filter(linked_user=captain).exists())
        self.assertEqual(short.players.count(), 2)

    def test_link_option_resolves_a_full_roster(self):
        captain = make_user('ghoul')
        team = make_team(
            captain,
            'Aogiri',
            ['Arima', 'Juzzou', 'King', 'One Eyed King', 'Touka'],
            game=self.game,
        )
        chosen = team.players.get(in_game_name='King')
        self.repair('--link', f'{team.pk}={chosen.pk}')
        chosen.refresh_from_db()
        self.assertEqual(chosen.linked_user_id, captain.pk)
        self.assertEqual(team.players.count(), 5)


class BadgeAndPermissionTests(RepairCommandTestCase):
    def setUp(self):
        super().setUp()
        self.captain = make_user('aizen')
        self.team = make_team(
            self.captain,
            'Soul Society',
            ['Aizen', 'Byakuya', 'Chad', 'Ichigo', 'Ulquorria'],
            game=self.game,
        )
        self.repair()

    def test_badge_follows_the_linked_captain_only(self):
        response = self.client.get(reverse('team_detail', args=[self.team.pk]))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertEqual(html.count('roster__role">Captain'), 1)
        self.assertEqual(html.count('roster__role">Player'), 4)
        self.assertEqual(response.context['captain_player'].in_game_name, 'Aizen')

    def test_captain_cannot_be_removed(self):
        captain_player = self.team.captain_player
        self.client.login(username='aizen', password='StrongPass123')
        self.client.post(reverse('player_delete', args=[captain_player.pk]))
        self.assertTrue(Player.objects.filter(pk=captain_player.pk).exists())

    def test_rosters_and_registrations_are_unchanged_by_the_repair(self):
        organizer = make_user('organizer')
        tournament = Tournament.objects.create(
            name='Legacy Cup',
            game=self.game,
            organizer=organizer,
            maximum_teams=4,
        )
        Registration.objects.create(
            tournament=tournament,
            team=self.team,
            status=Registration.APPROVED,
        )
        before_players = Player.objects.count()
        before_team_captain = self.team.captain_id
        self.repair()
        self.assertEqual(Player.objects.count(), before_players)
        self.assertEqual(self.team.players.count(), 5)
        self.assertEqual(Team.objects.get(pk=self.team.pk).captain_id, before_team_captain)
        self.assertEqual(tournament.registrations.count(), 1)
        self.assertEqual(Match.objects.count(), 0)

    def test_other_games_are_not_touched(self):
        other_game = Game.objects.create(name='Overwatch Test', team_size=5)
        other_captain = make_user('skipper')
        other_team = make_team(
            other_captain,
            'Penguins',
            ['Kowalski', 'Rico', 'Private', 'Skipper', 'Julien'],
            game=other_game,
        )
        self.repair()
        self.assertFalse(other_team.players.filter(linked_user=other_captain).exists())
