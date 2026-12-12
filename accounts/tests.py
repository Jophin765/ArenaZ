import re

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from teams.models import Game, Player, Team
from tournaments.models import Match, Registration, Tournament

from .models import Profile


class SignupTests(TestCase):
    def signup(self, username='newcaptain', email='cap@example.com', extra=None):
        data = {
            'display_name': username.title(),
            'username': username,
            'email': email,
            'password1': 'StrongPass123',
            'password2': 'StrongPass123',
        }
        if extra:
            data.update(extra)
        return self.client.post(reverse('signup'), data)

    def test_signup_creates_captain_profile(self):
        response = self.signup()
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='newcaptain')
        self.assertEqual(user.profile.role, Profile.CAPTAIN)
        self.assertTrue(user.check_password('StrongPass123'))

    def test_signup_ignores_role_field(self):
        response = self.signup(username='sneaky', extra={'role': Profile.ORGANIZER})
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='sneaky')
        self.assertEqual(user.profile.role, Profile.CAPTAIN)

    def test_duplicate_username_rejected(self):
        User.objects.create_user(username='taken', password='StrongPass123')
        response = self.signup(username='taken')
        self.assertEqual(response.status_code, 200)
        self.assertIn('username', response.context['form'].errors)
        self.assertEqual(User.objects.filter(username='taken').count(), 1)

    def test_duplicate_email_rejected(self):
        User.objects.create_user(username='first', email='same@example.com', password='StrongPass123')
        response = self.signup(username='second', email='same@example.com')
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)

    def test_authenticated_user_cannot_reach_signup(self):
        User.objects.create_user(username='captain', password='StrongPass123')
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 302)


class AccessTests(TestCase):
    def setUp(self):
        self.captain = User.objects.create_user(username='captain', password='StrongPass123')
        self.organizer = User.objects.create_user(username='organizer', password='StrongPass123')
        self.organizer.profile.role = Profile.ORGANIZER
        self.organizer.profile.save()

    def test_anonymous_cannot_open_dashboard(self):
        response = self.client.get(reverse('organizer_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_anonymous_cannot_create_team(self):
        response = self.client.get(reverse('team_create'))
        self.assertEqual(response.status_code, 302)

    def test_captain_cannot_open_organizer_pages(self):
        self.client.login(username='captain', password='StrongPass123')
        self.assertEqual(self.client.get(reverse('organizer_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('tournament_create')).status_code, 403)

    def test_organizer_dashboard_opens_for_organizer(self):
        self.client.login(username='organizer', password='StrongPass123')
        response = self.client.get(reverse('organizer_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_redirects_by_role(self):
        self.client.login(username='captain', password='StrongPass123')
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('captain_dashboard'))
        self.client.logout()
        self.client.login(username='organizer', password='StrongPass123')
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('organizer_dashboard'))

    def test_captain_cannot_change_role_through_signup(self):
        self.client.login(username='captain', password='StrongPass123')
        self.captain.profile.refresh_from_db()
        self.assertEqual(self.captain.profile.role, Profile.CAPTAIN)


class DashboardContextTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(name='Valorant Test', team_size=2)
        self.captain = User.objects.create_user(username='captain', password='StrongPass123')
        self.organizer = User.objects.create_user(username='organizer', password='StrongPass123')
        self.organizer.profile.role = Profile.ORGANIZER
        self.organizer.profile.save()
        self.team = Team.objects.create(name='Alpha', game=self.game, captain=self.captain)
        Player.objects.create(team=self.team, in_game_name='Ace')
        Player.objects.create(team=self.team, in_game_name='Bolt')
        self.rival = Team.objects.create(name='Beta', game=self.game, captain=self.organizer)
        self.tournament = Tournament.objects.create(
            name='Cup',
            game=self.game,
            organizer=self.organizer,
            maximum_teams=4,
            status=Tournament.REGISTRATION_OPEN,
        )
        Registration.objects.create(tournament=self.tournament, team=self.team)
        self.match = Match.objects.create(
            tournament=self.tournament,
            round_number=1,
            match_number=1,
            team_a=self.team,
            team_b=self.rival,
            status=Match.READY,
        )

    def test_organizer_dashboard_summary_uses_real_records(self):
        self.client.login(username='organizer', password='StrongPass123')
        response = self.client.get(reverse('organizer_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['summary']['total'], 1)
        self.assertEqual(response.context['summary']['registration_open'], 1)
        self.assertEqual(response.context['summary']['pending'], 1)
        self.assertEqual(response.context['summary']['ongoing'], 0)

    def test_captain_dashboard_lists_ready_match(self):
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.get(reverse('captain_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.match, response.context['upcoming_matches'])

    def test_captain_dashboard_hides_other_captain_teams(self):
        self.client.login(username='captain', password='StrongPass123')
        response = self.client.get(reverse('captain_dashboard'))
        self.assertEqual(list(response.context['teams']), [self.team])


class NavigationActiveStateTests(TestCase):
    def setUp(self):
        self.captain = User.objects.create_user(username='navcaptain', password='StrongPass123')
        self.captain.profile.role = Profile.CAPTAIN
        self.captain.profile.save()
        self.organizer = User.objects.create_user(username='navorg', password='StrongPass123')
        self.organizer.profile.role = Profile.ORGANIZER
        self.organizer.profile.save()
        self.game = Game.objects.create(name='Nav Game', team_size=2)
        self.team = Team.objects.create(name='NavTeam', game=self.game, captain=self.captain)
        self.tournament = Tournament.objects.create(
            name='NavCup', game=self.game, organizer=self.organizer,
            maximum_teams=4, status=Tournament.DRAFT,
        )

    def _active_label(self, html):
        m = re.search(r'class="nav__link[^"]*\bis-active\b[^"]*"[^>]*>([^<]+)</a>', html)
        return m.group(1).strip() if m else None

    def test_settings_page_activates_settings_only(self):
        self.client.login(username='navcaptain', password='StrongPass123')
        response = self.client.get(reverse('account_settings'))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertEqual(self._active_label(html), 'Settings')
        self.assertEqual(html.count('is-active'), 1)

    def test_dashboard_pages_activate_dashboard_only(self):
        self.client.force_login(self.captain)
        response = self.client.get(reverse('captain_dashboard'), follow=True)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertEqual(self._active_label(html), 'Dashboard')
        self.assertEqual(html.count('is-active'), 1)
        self.client.logout()
        self.client.force_login(self.organizer)
        response = self.client.get(reverse('organizer_dashboard'))
        html = response.content.decode()
        self.assertEqual(self._active_label(html), 'Dashboard')
        self.assertEqual(html.count('is-active'), 1)

    def test_public_pages_activate_correct_item(self):
        checks = [
            (reverse('home'), 'Home'),
            (reverse('game_list'), 'Games'),
            (reverse('game_detail', args=[self.game.pk]), 'Games'),
            (reverse('team_list'), 'Teams'),
            (reverse('team_detail', args=[self.team.pk]), 'Teams'),
            (reverse('tournament_list'), 'Tournaments'),
            (reverse('tournament_detail', args=[self.tournament.pk]), 'Tournaments'),
            (reverse('champion_archive'), 'Champions'),
        ]
        for url, expected in checks:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertEqual(self._active_label(html), expected)
                self.assertEqual(html.count('is-active'), 1)

    def test_login_and_signup_have_no_false_active(self):
        for name in ('login', 'signup'):
            with self.subTest(url_name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertIsNone(self._active_label(response.content.decode()))

