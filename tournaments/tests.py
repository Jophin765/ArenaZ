import math

from django.contrib.auth.models import User
from django.db.models import Max
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from teams.models import Game, Player, Team

from .bracket import generate_bracket, next_power_of_two, record_result
from .models import Match, Registration, Tournament


def create_captain(username):
    return User.objects.create_user(username=username, password='StrongPass123')


def create_organizer(username='organizer'):
    user = User.objects.create_user(username=username, password='StrongPass123')
    user.profile.role = Profile.ORGANIZER
    user.profile.save()
    return user


def create_team(captain, game, name, player_count=None):
    team = Team.objects.create(name=name, game=game, captain=captain)
    count = game.team_size if player_count is None else player_count
    for index in range(count):
        Player.objects.create(team=team, in_game_name=f'{name}Player{index}')
    return team


def create_tournament(organizer, game, maximum_teams=8, status=Tournament.DRAFT, name='Cup'):
    return Tournament.objects.create(
        name=name,
        game=game,
        organizer=organizer,
        maximum_teams=maximum_teams,
        status=status,
    )


def add_approved_teams(tournament, count):
    teams = []
    for index in range(count):
        captain = create_captain(f'captain_{tournament.pk}_{index}')
        team = create_team(captain, tournament.game, f'Team{tournament.pk}_{index}')
        Registration.objects.create(
            tournament=tournament,
            team=team,
            status=Registration.APPROVED,
        )
        teams.append(team)
    return teams


class RegistrationViewTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.other_game = Game.objects.create(name='Dota 2 Test', team_size=2)
        self.organizer = create_organizer()
        self.captain = create_captain('captain')
        self.tournament = create_tournament(
            self.organizer,
            self.game,
            maximum_teams=2,
            status=Tournament.REGISTRATION_OPEN,
        )
        self.team = create_team(self.captain, self.game, 'Alpha')

    def test_valid_registration_succeeds(self):
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': self.team.pk},
        )
        self.assertEqual(response.status_code, 302)
        registration = Registration.objects.get(tournament=self.tournament, team=self.team)
        self.assertEqual(registration.status, Registration.PENDING)

    def test_duplicate_registration_rejected(self):
        Registration.objects.create(tournament=self.tournament, team=self.team)
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': self.team.pk},
        )
        self.assertEqual(
            Registration.objects.filter(tournament=self.tournament, team=self.team).count(),
            1,
        )

    def test_closed_registration_rejected(self):
        self.tournament.status = Tournament.DRAFT
        self.tournament.save()
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': self.team.pk},
        )
        self.assertEqual(Registration.objects.count(), 0)

    def test_full_tournament_rejected(self):
        first = create_captain('first')
        second = create_captain('second')
        Registration.objects.create(
            tournament=self.tournament,
            team=create_team(first, self.game, 'One'),
            status=Registration.APPROVED,
        )
        Registration.objects.create(
            tournament=self.tournament,
            team=create_team(second, self.game, 'Two'),
            status=Registration.APPROVED,
        )
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': self.team.pk},
        )
        self.assertFalse(
            Registration.objects.filter(tournament=self.tournament, team=self.team).exists(),
        )

    def test_rejected_registrations_do_not_take_capacity(self):
        first = create_captain('first')
        second = create_captain('second')
        Registration.objects.create(
            tournament=self.tournament,
            team=create_team(first, self.game, 'One'),
            status=Registration.REJECTED,
        )
        Registration.objects.create(
            tournament=self.tournament,
            team=create_team(second, self.game, 'Two'),
            status=Registration.REJECTED,
        )
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': self.team.pk},
        )
        self.assertTrue(
            Registration.objects.filter(tournament=self.tournament, team=self.team).exists(),
        )

    def test_team_from_other_game_rejected(self):
        other_team = create_team(self.captain, self.other_game, 'Other')
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': other_team.pk},
        )
        self.assertEqual(Registration.objects.count(), 0)

    def test_team_without_full_roster_rejected(self):
        short_team = create_team(self.captain, self.game, 'Short', player_count=1)
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': short_team.pk},
        )
        self.assertEqual(Registration.objects.count(), 0)

    def test_other_captain_team_rejected(self):
        other = create_captain('other')
        other_team = create_team(other, self.game, 'Enemy')
        self.client.login(username='captain', password='StrongPass123')
        self.client.post(
            reverse('register_team', args=[self.tournament.pk]),
            {'team': other_team.pk},
        )
        self.assertEqual(Registration.objects.count(), 0)


class RegistrationApprovalTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.other_organizer = create_organizer('other_organizer')
        self.captain = create_captain('captain')
        self.tournament = create_tournament(
            self.organizer,
            self.game,
            maximum_teams=2,
            status=Tournament.REGISTRATION_OPEN,
        )
        self.team = create_team(self.captain, self.game, 'Alpha')
        self.registration = Registration.objects.create(
            tournament=self.tournament,
            team=self.team,
        )

    def test_captain_cannot_approve_registration(self):
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(reverse('approve_registration', args=[self.registration.pk]))
        self.assertEqual(response.status_code, 403)
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.PENDING)

    def test_other_organizer_cannot_approve_registration(self):
        self.client.login(username='other_organizer', password='StrongPass123')
        response = self.client.post(reverse('approve_registration', args=[self.registration.pk]))
        self.assertEqual(response.status_code, 403)
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.PENDING)

    def test_owner_can_approve_and_reject(self):
        self.client.login(username='organizer', password='StrongPass123')
        self.client.post(reverse('approve_registration', args=[self.registration.pk]))
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.APPROVED)
        self.client.post(reverse('reject_registration', args=[self.registration.pk]))
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.REJECTED)

    def test_approval_stops_at_maximum_capacity(self):
        second_team = create_team(create_captain('second'), self.game, 'Beta')
        Registration.objects.create(
            tournament=self.tournament,
            team=second_team,
            status=Registration.APPROVED,
        )
        third_team = create_team(create_captain('third'), self.game, 'Gamma')
        Registration.objects.create(
            tournament=self.tournament,
            team=third_team,
            status=Registration.APPROVED,
        )
        self.client.login(username='organizer', password='StrongPass123')
        self.client.post(reverse('approve_registration', args=[self.registration.pk]))
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.PENDING)


class TournamentPermissionTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.other_organizer = create_organizer('other_organizer')
        self.captain = create_captain('captain')
        self.tournament = create_tournament(self.organizer, self.game, maximum_teams=4)

    def test_captain_cannot_open_registration(self):
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.post(reverse('open_registration', args=[self.tournament.pk]))
        self.assertEqual(response.status_code, 403)
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.DRAFT)

    def test_other_organizer_cannot_edit_tournament(self):
        self.client.login(username='other_organizer', password='StrongPass123')
        response = self.client.post(
            reverse('tournament_edit', args=[self.tournament.pk]),
            {'name': 'Hacked', 'game': self.game.pk, 'maximum_teams': 4},
        )
        self.assertEqual(response.status_code, 403)
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.name, 'Cup')

    def test_owner_can_open_and_close_registration(self):
        self.client.login(username='organizer', password='StrongPass123')
        self.client.post(reverse('open_registration', args=[self.tournament.pk]))
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.REGISTRATION_OPEN)
        self.client.post(reverse('close_registration', args=[self.tournament.pk]))
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.REGISTRATION_CLOSED)


class BracketGenerationTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()

    def test_brackets_between_two_and_eight_teams(self):
        for count in range(2, 9):
            with self.subTest(count=count):
                tournament = create_tournament(
                    self.organizer,
                    self.game,
                    maximum_teams=8,
                    name=f'Cup {count}',
                )
                teams = add_approved_teams(tournament, count)
                generate_bracket(tournament)

                size = next_power_of_two(count)
                rounds = int(math.log2(size))
                matches = Match.objects.filter(tournament=tournament)

                self.assertEqual(matches.count(), size - 1)
                self.assertEqual(matches.filter(status=Match.BYE).count(), size - count)
                self.assertEqual(
                    matches.aggregate(highest=Max('round_number'))['highest'],
                    rounds,
                )

                first_round = matches.filter(round_number=1).order_by('match_number')
                self.assertEqual(first_round.count(), size // 2)
                placed = set()
                for match in first_round:
                    self.assertFalse(match.team_a is None and match.team_b is None)
                    if match.team_a:
                        placed.add(match.team_a_id)
                    if match.team_b:
                        placed.add(match.team_b_id)
                self.assertEqual(placed, {team.pk for team in teams})

                for match in matches.filter(status=Match.BYE):
                    self.assertEqual(match.winner_id, match.team_a_id)
                    if rounds > 1:
                        next_match = matches.get(
                            round_number=2,
                            match_number=(match.match_number + 1) // 2,
                        )
                        self.assertIn(
                            match.winner_id,
                            [next_match.team_a_id, next_match.team_b_id],
                        )

                tournament.refresh_from_db()
                self.assertEqual(tournament.status, Tournament.ONGOING)

    def test_duplicate_bracket_generation_blocked(self):
        tournament = create_tournament(self.organizer, self.game, maximum_teams=8)
        add_approved_teams(tournament, 4)
        generate_bracket(tournament)
        match_count = Match.objects.filter(tournament=tournament).count()
        with self.assertRaises(ValueError):
            generate_bracket(tournament)
        self.assertEqual(Match.objects.filter(tournament=tournament).count(), match_count)

    def test_bracket_needs_two_teams(self):
        tournament = create_tournament(self.organizer, self.game, maximum_teams=8)
        add_approved_teams(tournament, 1)
        with self.assertRaises(ValueError):
            generate_bracket(tournament)
        self.assertEqual(Match.objects.count(), 0)

    def test_bracket_blocked_while_registration_open(self):
        tournament = create_tournament(
            self.organizer,
            self.game,
            maximum_teams=8,
            status=Tournament.REGISTRATION_OPEN,
        )
        add_approved_teams(tournament, 4)
        with self.assertRaises(ValueError):
            generate_bracket(tournament)
        self.assertEqual(Match.objects.count(), 0)

    def test_bracket_view_blocks_other_organizer(self):
        tournament = create_tournament(self.organizer, self.game, maximum_teams=8)
        add_approved_teams(tournament, 4)
        other = create_organizer('other_organizer')
        self.client.login(username=other.username, password='StrongPass123')
        response = self.client.post(reverse('generate_bracket', args=[tournament.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Match.objects.count(), 0)

    def test_owner_generates_bracket_through_view(self):
        tournament = create_tournament(self.organizer, self.game, maximum_teams=8)
        add_approved_teams(tournament, 4)
        self.client.login(username='organizer', password='StrongPass123')
        response = self.client.post(reverse('generate_bracket', args=[tournament.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Match.objects.filter(tournament=tournament).count(), 3)


class BracketViewTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.tournament = create_tournament(self.organizer, self.game, maximum_teams=4)
        add_approved_teams(self.tournament, 4)
        generate_bracket(self.tournament)

    def test_round_labels_and_owner_flag(self):
        self.client.login(username='organizer', password='StrongPass123')
        response = self.client.get(reverse('bracket', args=[self.tournament.pk]))
        self.assertEqual([item['label'] for item in response.context['rounds']], ['Semifinal', 'Final'])
        self.assertTrue(response.context['is_owner'])

    def test_public_bracket_is_read_only(self):
        response = self.client.get(reverse('bracket', args=[self.tournament.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_owner'])


class PageTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.captain = create_captain('captain')
        self.team = create_team(self.captain, self.game, 'Alpha')
        self.tournament = create_tournament(
            self.organizer,
            self.game,
            maximum_teams=4,
            status=Tournament.REGISTRATION_OPEN,
        )
        Registration.objects.create(
            tournament=self.tournament,
            team=self.team,
            status=Registration.APPROVED,
        )

    def test_public_pages_render(self):
        for name in ('home', 'tournament_list', 'team_list', 'game_list'):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('tournament_detail', args=[self.tournament.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('team_detail', args=[self.team.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('bracket', args=[self.tournament.pk])).status_code,
            200,
        )

    def test_organizer_pages_render(self):
        self.client.login(username='organizer', password='StrongPass123')
        self.assertEqual(self.client.get(reverse('organizer_dashboard')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('registration_list', args=[self.tournament.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('tournament_edit', args=[self.tournament.pk])).status_code,
            200,
        )

    def test_captain_pages_render(self):
        self.client.login(username='captain', password='StrongPass123')
        self.assertEqual(self.client.get(reverse('captain_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('team_create')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('register_team', args=[self.tournament.pk])).status_code,
            200,
        )


class ChampionArchiveTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.captain = create_captain('captain')
        self.team = create_team(self.captain, self.game, 'Alpha')
        self.champion_event = create_tournament(
            self.organizer,
            self.game,
            name='Finished cup',
            status=Tournament.COMPLETED,
        )
        self.champion_event.champion = self.team
        self.champion_event.save()
        self.championless_event = create_tournament(
            self.organizer,
            self.game,
            name='Empty cup',
            status=Tournament.COMPLETED,
        )
        self.live_event = create_tournament(
            self.organizer,
            self.game,
            name='Live cup',
            status=Tournament.ONGOING,
        )
        self.live_event.champion = self.team
        self.live_event.save()

    def test_archive_lists_only_completed_champions(self):
        response = self.client.get(reverse('champion_archive'))
        self.assertEqual(response.status_code, 200)
        tournaments = list(response.context['tournaments'])
        self.assertIn(self.champion_event, tournaments)
        self.assertNotIn(self.championless_event, tournaments)
        self.assertNotIn(self.live_event, tournaments)

    def test_home_links_to_full_archive(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, reverse('champion_archive'))


class MatchResultTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.organizer = create_organizer()
        self.tournament = create_tournament(self.organizer, self.game, maximum_teams=4)
        self.teams = add_approved_teams(self.tournament, 4)
        generate_bracket(self.tournament)

    def get_match(self, round_number, match_number):
        return Match.objects.get(
            tournament=self.tournament,
            round_number=round_number,
            match_number=match_number,
        )

    def test_valid_result_sets_winner_and_advances(self):
        match = self.get_match(1, 1)
        record_result(match, 13, 7)
        match.refresh_from_db()
        self.assertEqual(match.status, Match.COMPLETED)
        self.assertEqual(match.winner, match.team_a)
        self.assertEqual(match.score_a, 13)
        self.assertEqual(match.score_b, 7)
        final = self.get_match(2, 1)
        self.assertEqual(final.team_a, match.winner)

    def test_second_round_slot_for_even_match_number(self):
        match = self.get_match(1, 2)
        record_result(match, 4, 10)
        self.assertEqual(match.winner, match.team_b)
        final = self.get_match(2, 1)
        self.assertEqual(final.team_b, match.winner)

    def test_negative_scores_rejected(self):
        match = self.get_match(1, 1)
        with self.assertRaises(ValueError):
            record_result(match, -1, 3)
        match.refresh_from_db()
        self.assertEqual(match.status, Match.READY)

    def test_tied_scores_rejected(self):
        match = self.get_match(1, 1)
        with self.assertRaises(ValueError):
            record_result(match, 5, 5)
        match.refresh_from_db()
        self.assertIsNone(match.winner)

    def test_completed_match_cannot_be_submitted_again(self):
        match = self.get_match(1, 1)
        record_result(match, 2, 0)
        with self.assertRaises(ValueError):
            record_result(match, 9, 0)

    def test_result_needs_both_teams(self):
        tournament = create_tournament(self.organizer, self.game, maximum_teams=8, name='Bye cup')
        add_approved_teams(tournament, 5)
        generate_bracket(tournament)
        pending = Match.objects.filter(tournament=tournament, status=Match.PENDING).first()
        with self.assertRaises(ValueError):
            record_result(pending, 3, 1)

    def test_bye_match_rejects_score(self):
        tournament = create_tournament(self.organizer, self.game, maximum_teams=8, name='Bye cup')
        add_approved_teams(tournament, 3)
        generate_bracket(tournament)
        bye_match = Match.objects.get(tournament=tournament, status=Match.BYE)
        with self.assertRaises(ValueError):
            record_result(bye_match, 1, 0)

    def test_final_match_declares_champion(self):
        first = self.get_match(1, 1)
        record_result(first, 5, 1)
        second = self.get_match(1, 2)
        record_result(second, 2, 6)
        final = self.get_match(2, 1)
        self.assertEqual(final.status, Match.READY)
        record_result(final, 7, 3)
        self.tournament.refresh_from_db()
        final.refresh_from_db()
        self.assertEqual(self.tournament.champion, final.winner)
        self.assertEqual(self.tournament.status, Tournament.COMPLETED)

    def test_view_enters_result(self):
        match = self.get_match(1, 1)
        self.client.login(username='organizer', password='StrongPass123')
        response = self.client.post(
            reverse('enter_result', args=[match.pk]),
            {'score_a': 3, 'score_b': 1},
        )
        self.assertEqual(response.status_code, 302)
        match.refresh_from_db()
        self.assertEqual(match.status, Match.COMPLETED)

    def test_view_rejects_tied_score(self):
        match = self.get_match(1, 1)
        self.client.login(username='organizer', password='StrongPass123')
        response = self.client.post(
            reverse('enter_result', args=[match.pk]),
            {'score_a': 2, 'score_b': 2},
        )
        self.assertEqual(response.status_code, 200)
        match.refresh_from_db()
        self.assertEqual(match.status, Match.READY)

    def test_other_organizer_cannot_enter_result(self):
        match = self.get_match(1, 1)
        create_organizer('other_organizer')
        self.client.login(username='other_organizer', password='StrongPass123')
        response = self.client.post(
            reverse('enter_result', args=[match.pk]),
            {'score_a': 3, 'score_b': 1},
        )
        self.assertEqual(response.status_code, 403)
        match.refresh_from_db()
        self.assertEqual(match.status, Match.READY)

    def test_captain_cannot_enter_result(self):
        match = self.get_match(1, 1)
        captain = create_captain('captain')
        self.client.login(username=captain.username, password='StrongPass123')
        response = self.client.post(
            reverse('enter_result', args=[match.pk]),
            {'score_a': 3, 'score_b': 1},
        )
        self.assertEqual(response.status_code, 403)
