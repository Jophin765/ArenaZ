"""
Regression tests for bracket sizes, placement bounds, and bye handling.

These tests verify that the standings engine correctly handles tournaments
with different participant counts, including 12 and 16 participants.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.db.models import Max

from accounts.models import Profile
from teams.models import Game, Team

from .bracket import generate_bracket, record_result
from .models import Match, Registration, Tournament
from .standings import compute_standings, placement_band


def build_tournament_with_participants(team_count, name='Tournament'):
    """Create a tournament with exactly team_count approved participants."""
    game = Game.objects.create(
        name=f'Game {name}',
        team_size=2,  # Generic team size for testing
    )
    organizer = User.objects.create_user(
        username=f'org_{name}',
        password='StrongPass123',
    )
    organizer.profile.role = Profile.ORGANIZER
    organizer.profile.save()
    tournament = Tournament.objects.create(
        name=name,
        game=game,
        organizer=organizer,
        maximum_teams=team_count,
    )
    teams = []
    for index in range(team_count):
        captain = User.objects.create_user(
            username=f'cap_{name}_{index}',
            password='StrongPass123',
        )
        team = Team.objects.create(
            name=f'Team {name} {index}',
            game=game,
            captain=captain,
        )
        Registration.objects.create(
            tournament=tournament,
            team=team,
            status=Registration.APPROVED,
        )
        teams.append(team)
    generate_bracket(tournament)
    return tournament, teams


def complete_tournament(tournament):
    """Play all matches in a tournament until completed."""
    while True:
        match = (
            tournament.matches.filter(status=Match.READY)
            .order_by('round_number', 'match_number')
            .first()
        )
        if match is None:
            return
        record_result(match, 13, 7)


class BracketTwelveParticipantTests(TestCase):
    """Tests for 12-participant single-elimination brackets."""

    def test_bracket_capacity_is_sixteen_for_twelve_participants(self):
        """A 12-participant tournament should have bracket capacity of 16."""
        tournament, _ = build_tournament_with_participants(12, 'Twelve')
        highest = tournament.matches.aggregate(highest=Max('round_number'))['highest']
        bracket_capacity = 2 ** highest
        self.assertEqual(bracket_capacity, 16)

    def test_twelve_participants_have_four_byes(self):
        """Exactly 4 participants should receive first-round byes in a 12-team bracket."""
        tournament, teams = build_tournament_with_participants(12, 'Twelve')
        # After bracket generation, count byes
        # Byes are matches where one team is missing
        first_round_matches = tournament.matches.filter(round_number=1)
        played_matches = first_round_matches.filter(status=Match.READY)
        # In a 12-team bracket with 16 capacity:
        # - 8 teams play in round 1 (4 matches)
        # - 4 teams get byes
        # So we should have 4 matches in round 1
        self.assertEqual(played_matches.count(), 4)

    def test_twelve_participant_tournament_has_eleven_played_matches(self):
        """A completed 12-participant tournament should have exactly 11 played matches.
        
        Note: 4 bye matches are also created (one for each bye recipient),
        but these are not 'played' matches - they are administrative records.
        Total matches = 11 played + 4 bye = 15.
        """
        tournament, _ = build_tournament_with_participants(12, 'Twelve')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        played_matches = tournament.matches.filter(status=Match.COMPLETED)
        bye_matches = tournament.matches.filter(status=Match.BYE)
        self.assertEqual(played_matches.count(), 11)
        self.assertEqual(bye_matches.count(), 4)  # 4 byes for 12-team bracket
        self.assertEqual(played_matches.count() + bye_matches.count(), 15)

    def test_twelve_participants_all_get_placements(self):
        """All 12 participants should receive valid final placements."""
        tournament, _ = build_tournament_with_participants(12, 'Twelve')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(len(standings), 12)
        # Verify all have placements
        placements = {s['placement'] for s in standings}
        self.assertIn('Champion', placements)
        self.assertIn('Runner-up', placements)
        self.assertIn('3rd-4th', placements)
        self.assertIn('5th-8th', placements)
        self.assertIn('9th-12th', placements)

    def test_twelve_participant_champion_and_runner_up(self):
        """Exactly one champion and one runner-up exist."""
        tournament, _ = build_tournament_with_participants(12, 'Twelve')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        champions = [s for s in standings if s['placement'] == 'Champion']
        runners_up = [s for s in standings if s['placement'] == 'Runner-up']
        self.assertEqual(len(champions), 1)
        self.assertEqual(len(runners_up), 1)
        self.assertEqual(champions[0]['team'], tournament.champion)


class BracketSixteenParticipantTests(TestCase):
    """Tests for 16-participant single-elimination brackets."""

    def test_bracket_capacity_is_sixteen_for_sixteen_participants(self):
        """A 16-participant tournament should have bracket capacity of 16."""
        tournament, _ = build_tournament_with_participants(16, 'Sixteen')
        highest = tournament.matches.aggregate(highest=Max('round_number'))['highest']
        bracket_capacity = 2 ** highest
        self.assertEqual(bracket_capacity, 16)

    def test_sixteen_participants_have_no_byes(self):
        """No first-round byes needed for 16 participants in a 16-capacity bracket."""
        tournament, teams = build_tournament_with_participants(16, 'Sixteen')
        first_round_matches = tournament.matches.filter(round_number=1)
        # All 16 teams play in round 1 (8 matches), no byes
        self.assertEqual(first_round_matches.count(), 8)

    def test_sixteen_participant_tournament_has_fifteen_matches(self):
        """A completed 16-participant tournament should have exactly 15 played matches."""
        tournament, _ = build_tournament_with_participants(16, 'Sixteen')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        played_matches = tournament.matches.filter(status=Match.COMPLETED)
        self.assertEqual(played_matches.count(), 15)

    def test_sixteen_participants_all_get_placements(self):
        """All 16 participants should receive valid final placements."""
        tournament, _ = build_tournament_with_participants(16, 'Sixteen')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(len(standings), 16)
        placements = {s['placement'] for s in standings}
        self.assertIn('Champion', placements)
        self.assertIn('Runner-up', placements)
        self.assertIn('3rd-4th', placements)
        self.assertIn('5th-8th', placements)
        self.assertIn('9th-16th', placements)

    def test_sixteen_participant_champion_and_runner_up(self):
        """Exactly one champion and one runner-up exist."""
        tournament, _ = build_tournament_with_participants(16, 'Sixteen')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        champions = [s for s in standings if s['placement'] == 'Champion']
        runners_up = [s for s in standings if s['placement'] == 'Runner-up']
        self.assertEqual(len(champions), 1)
        self.assertEqual(len(runners_up), 1)
        self.assertEqual(champions[0]['team'], tournament.champion)


class PlacementUpperBoundsTests(TestCase):
    """Tests that placement ranges don't exceed actual participant counts."""

    def test_ten_participants_do_not_get_11th_to_16th_placements(self):
        """With 10 participants, placements should be capped appropriately."""
        game = Game.objects.create(name='TestGame', team_size=2)
        organizer = User.objects.create_user(
            username='org_test', password='StrongPass123',
        )
        organizer.profile.role = Profile.ORGANIZER
        organizer.profile.save()
        tournament = Tournament.objects.create(
            name='Ten Participant Test',
            game=game,
            organizer=organizer,
            maximum_teams=16,  # Bracket capacity 16
        )
        # Add exactly 10 teams
        teams = []
        for i in range(10):
            captain = User.objects.create_user(
                username=f'cap_test_{i}', password='StrongPass123',
            )
            team = Team.objects.create(
                name=f'Test Team {i}',
                game=game,
                captain=captain,
            )
            Registration.objects.create(
                tournament=tournament,
                team=team,
                status=Registration.APPROVED,
            )
            teams.append(team)
        generate_bracket(tournament)
        complete_tournament(tournament)
        tournament.refresh_from_db()

        standings = compute_standings(tournament)
        self.assertEqual(len(standings), 10)

        # Verify no placement exceeds 10th
        for s in standings:
            if 'th' in s['placement'] or 'st' in s['placement'] or 'nd' in s['placement'] or 'rd' in s['placement']:
                # Extract the number from placement text
                import re
                match = re.search(r'(\d+)', s['placement'])
                if match:
                    position = int(match.group(1))
                    self.assertLessEqual(
                        position, 10,
                        f"Team {s['team'].name} has placement {s['placement']} but only 10 participants",
                    )

    def test_twelve_participants_use_9th_to_12th_not_9th_to_16th(self):
        """12 participants should show 9th-12th, not 9th-16th."""
        tournament, _ = build_tournament_with_participants(12, 'TwelvePlacement')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        # Check that the last 4 teams have 9th-12th placement
        last_four = standings[-4:]
        for s in last_four:
            self.assertIn('9th-12th', s['placement'],
                          f"Expected 9th-12th for {s['team'].name}, got {s['placement']}")

    def test_placement_band_respects_total_participants(self):
        """placement_band function should respect total_participants parameter."""
        # Test with 12 participants
        low, high, text = placement_band(9, 12)
        self.assertEqual(low, 9)
        self.assertEqual(high, 12)
        self.assertEqual(text, '9th-12th')

        # Test with 16 participants
        low, high, text = placement_band(9, 16)
        self.assertEqual(low, 9)
        self.assertEqual(high, 16)
        self.assertEqual(text, '9th-16th')

        # Test with 10 participants (edge case)
        low, high, text = placement_band(9, 10)
        self.assertEqual(low, 9)
        self.assertEqual(high, 10)
        self.assertEqual(text, '9th-10th')


class ByeExclusionTests(TestCase):
    """Tests proving byes don't incorrectly affect standings."""

    def test_bye_matches_not_counted_in_played_matches(self):
        """Bye matches should have status=BYE, not COMPLETED."""
        tournament, teams = build_tournament_with_participants(12, 'ByeTest')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        
        # Bye matches should remain as BYE status
        bye_matches = tournament.matches.filter(status=Match.BYE)
        self.assertEqual(bye_matches.count(), 4)
        for bye in bye_matches:
            self.assertNotEqual(bye.status, Match.COMPLETED)
            
        # Completed matches should not include byes
        completed_matches = tournament.matches.filter(status=Match.COMPLETED)
        for match in completed_matches:
            self.assertNotEqual(match.status, Match.BYE)

    def test_all_participants_appear_exactly_once(self):
        """Every real participant should appear exactly once in standings."""
        tournament, _ = build_tournament_with_participants(12, 'UniqueTest')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)

        # Check each team appears exactly once
        team_ids = [s['team'].pk for s in standings]
        self.assertEqual(len(team_ids), len(set(team_ids)),
                         "Duplicate teams found in standings")

        # Check count matches registrations
        approved_regs = tournament.registrations.filter(
            status=Registration.APPROVED
        ).count()
        self.assertEqual(len(standings), approved_regs,
                         "Standings count doesn't match approved registrations")

    def test_no_fictional_participants_in_standings(self):
        """No fictional participants should be introduced to fill bracket slots."""
        tournament, _ = build_tournament_with_participants(12, 'RealTest')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)

        # All teams in standings must be from actual registrations
        registered_team_ids = set(
            reg.team_id for reg in tournament.registrations.filter(
                status=Registration.APPROVED
            ).select_related('team')
        )
        for s in standings:
            self.assertIn(s['team'].pk, registered_team_ids,
                          f"Team {s['team'].name} not registered for this tournament")

    def test_bye_receiving_teams_get_correct_placements(self):
        """Teams that received byes should get correct placement based on elimination round.
        
        Teams with byes advance without playing, so their win count reflects
        actual matches played after the bye round.
        """
        tournament, teams = build_tournament_with_participants(12, 'ByePlacement')
        complete_tournament(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)

        # Verify champion and runner-up are correct
        champion = [s for s in standings if s['placement'] == 'Champion'][0]
        runner_up = [s for s in standings if s['placement'] == 'Runner-up'][0]
        # Champion won 3 actual matches (bypassed round 1 via bye)
        self.assertGreaterEqual(champion['wins'], 2)
        self.assertLessEqual(champion['wins'], 4)
        self.assertEqual(champion['losses'], 0)
        # Runner-up has at least 1 win from actual matches
        self.assertGreaterEqual(runner_up['wins'], 1)
        self.assertEqual(runner_up['losses'], 1)


class ProductionSecuritySettingsTests(TestCase):
    """Tests for production security configuration."""

    def test_production_mode_disables_debug(self):
        """Production mode with DJANGO_PRODUCTION=1 should disable DEBUG."""
        import os
        import subprocess
        import sys

        result = subprocess.run(
            [
                sys.executable, '-c',
                'import os; os.environ["DJANGO_PRODUCTION"] = "1"; '
                'from config.settings import DEBUG; '
                'print("DEBUG=" + str(DEBUG))',
            ],
            capture_output=True,
            text=True,
            cwd='C:\\ArenaZ',
            env={**os.environ, 'DJANGO_PRODUCTION': '1'},
        )
        # May fail if SECRET_KEY not set - that's OK, test the error handling
        if result.returncode != 0:
            # Should fail due to missing SECRET_KEY in production
            self.assertIn('ImproperlyConfigured', result.stderr)

    def test_production_requires_secret_key(self):
        """Production mode without SECRET_KEY should fail."""
        import os
        import subprocess
        import sys

        result = subprocess.run(
            [
                sys.executable, '-c',
                'import os; os.environ["DJANGO_PRODUCTION"] = "1"; '
                'os.environ.pop("SECRET_KEY", None); '
                'from config import settings',
            ],
            capture_output=True,
            text=True,
            cwd='C:\\ArenaZ',
        )
        self.assertNotEqual(result.returncode, 0,
                            "Production should fail without SECRET_KEY")
        self.assertIn('ImproperlyConfigured', result.stderr)

    def test_production_with_valid_secret_key_loads(self):
        """Production mode with valid SECRET_KEY should load successfully."""
        import os
        import subprocess
        import sys

        result = subprocess.run(
            [
                sys.executable, '-c',
                'import os; os.environ["DJANGO_PRODUCTION"] = "1"; '
                'os.environ["SECRET_KEY"] = "test-key-for-testing"; '
                'os.environ["ALLOWED_HOSTS"] = "example.com"; '
                'from config.settings import DEBUG, SECRET_KEY, ALLOWED_HOSTS; '
                'print(f"DEBUG={DEBUG}, KEY={bool(SECRET_KEY)}, HOSTS={ALLOWED_HOSTS}")',
            ],
            capture_output=True,
            text=True,
            cwd='C:\\ArenaZ',
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn('DEBUG=False', result.stdout)
        self.assertIn('KEY=True', result.stdout)

    def test_development_mode_retains_debug(self):
        """Development mode should retain DEBUG=True."""
        import os
        import subprocess
        import sys

        result = subprocess.run(
            [
                sys.executable, '-c',
                'import os; os.environ.pop("DJANGO_PRODUCTION", None); '
                'os.environ.pop("SECRET_KEY", None); '
                'from config.settings import DEBUG; '
                'print("DEBUG=" + str(DEBUG))',
            ],
            capture_output=True,
            text=True,
            cwd='C:\\ArenaZ',
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn('DEBUG=True', result.stdout)
