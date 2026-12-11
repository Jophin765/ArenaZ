from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from teams.models import Game, Team

from .bracket import generate_bracket, record_result
from .models import Match, Registration, Tournament
from .standings import compute_standings


def build_tournament(team_count, name='Cup'):
    game = Game.objects.create(name=f'Game {name}', team_size=2)
    organizer = User.objects.create_user(username=f'org_{name}', password='StrongPass123')
    organizer.profile.role = Profile.ORGANIZER
    organizer.profile.save()
    tournament = Tournament.objects.create(
        name=name,
        game=game,
        organizer=organizer,
        maximum_teams=max(team_count, 2),
    )
    teams = []
    for index in range(team_count):
        captain = User.objects.create_user(username=f'cap_{name}_{index}', password='StrongPass123')
        team = Team.objects.create(name=f'Team {name} {index}', game=game, captain=captain)
        Registration.objects.create(
            tournament=tournament,
            team=team,
            status=Registration.APPROVED,
        )
        teams.append(team)
    generate_bracket(tournament)
    return tournament, teams


def play_bracket(tournament):
    while True:
        match = (
            tournament.matches.filter(status=Match.READY)
            .order_by('round_number', 'match_number')
            .first()
        )
        if match is None:
            return
        record_result(match, 13, 7)


class StandingsCalculationTests(TestCase):
    def test_points_are_the_sum_of_match_scores(self):
        tournament, teams = build_tournament(4, 'Four')
        play_bracket(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(standings[0]['team'], tournament.champion)
        self.assertEqual(standings[0]['points'], 26)
        self.assertEqual(standings[0]['wins'], 2)
        self.assertEqual(standings[0]['losses'], 0)
        self.assertEqual(standings[1]['points'], 20)
        self.assertEqual(standings[1]['wins'], 1)
        self.assertEqual(standings[1]['losses'], 1)

    def test_placement_comes_from_the_bracket(self):
        tournament, teams = build_tournament(4, 'Place')
        play_bracket(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(standings[0]['placement'], 'Champion')
        self.assertEqual(standings[1]['placement'], 'Runner-up')
        losing = [row for row in standings if row['placement'] == '3rd-4th']
        self.assertEqual(len(losing), 2)
        self.assertEqual([row['rank'] for row in standings], [1, 2, 3, 4])

    def test_eight_team_event_has_all_placements(self):
        tournament, teams = build_tournament(8, 'Eights')
        play_bracket(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(len(standings), 8)
        self.assertEqual(standings[0]['points'], 39)
        self.assertEqual(standings[1]['points'], 33)
        self.assertEqual(len([row for row in standings if row['placement'] == '5th-8th']), 4)
        self.assertEqual(len({row['team'].pk for row in standings}), 8)

    def test_champion_ranks_first_even_with_fewer_total_points(self):
        tournament, teams = build_tournament(4, 'Champ')
        first = tournament.matches.get(round_number=1, match_number=1)
        record_result(first, 40, 1)
        second = tournament.matches.get(round_number=1, match_number=2)
        record_result(second, 30, 1)
        final = tournament.matches.get(round_number=2, match_number=1)
        record_result(final, 1, 2)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(standings[0]['team'], tournament.champion)
        self.assertEqual(standings[0]['placement'], 'Champion')
        self.assertGreater(standings[1]['points'], standings[0]['points'])

    def test_equal_points_use_wins_then_losses_then_name(self):
        tournament, teams = build_tournament(4, 'Tie')
        teams[1].name = 'Zulu'
        teams[1].save()
        teams[3].name = 'Alpha'
        teams[3].save()
        play_bracket(tournament)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        tied = [row for row in standings if row['points'] == 7]
        self.assertEqual([row['team'].name for row in tied], ['Alpha', 'Zulu'])

    def test_incomplete_tournament_keeps_provisional_standings(self):
        tournament, teams = build_tournament(4, 'Live')
        match = tournament.matches.filter(status=Match.READY).first()
        record_result(match, 13, 7)
        tournament.refresh_from_db()
        standings = compute_standings(tournament)
        self.assertEqual(len(standings), 4)
        self.assertEqual(standings[0]['points'], 13)
        self.assertEqual(standings[0]['placement'], 'In contention')
        self.assertNotIn('Champion', [row['placement'] for row in standings])

    def test_approved_teams_without_matches_listed(self):
        tournament, teams = build_tournament(4, 'Fresh')
        for match in tournament.matches.all():
            match.delete()
        standings = compute_standings(tournament)
        self.assertEqual(len(standings), 4)
        self.assertEqual({row['points'] for row in standings}, {0})

    def test_bracket_sizes_produce_full_placement_list(self):
        for size in (2, 4, 8):
            with self.subTest(size=size):
                tournament, teams = build_tournament(size, f'Size{size}')
                play_bracket(tournament)
                tournament.refresh_from_db()
                standings = compute_standings(tournament)
                self.assertEqual(len(standings), size)
                self.assertEqual(standings[0]['team'], tournament.champion)
                self.assertEqual(len({row['team'].pk for row in standings}), size)


class StandingsPageTests(TestCase):
    def test_completed_tournament_page_shows_table(self):
        tournament, teams = build_tournament(4, 'Page')
        play_bracket(tournament)
        tournament.refresh_from_db()
        response = self.client.get(reverse('standings', args=[tournament.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['standings']), 4)
        self.assertContains(response, 'Champion')
        self.assertContains(response, '26')

    def test_ongoing_tournament_page_marks_standings_provisional(self):
        tournament, teams = build_tournament(4, 'Hidden')
        match = tournament.matches.filter(status=Match.READY).first()
        record_result(match, 13, 7)
        response = self.client.get(reverse('standings', args=[tournament.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Provisional')
        self.assertEqual(len(response.context['standings']), 4)
