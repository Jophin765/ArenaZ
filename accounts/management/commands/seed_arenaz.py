import hashlib
import json
import re
import secrets
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Profile
from accounts.seed_data import (
    OVERWATCH_TOURNAMENT,
    STREET_FIGHTER_PARTICIPANTS,
    STREET_FIGHTER_TOURNAMENT,
    TEAM_SEED,
)
from teams.models import Game, Player, Team
from tournaments.bracket import generate_bracket, record_result
from tournaments.models import Match, Registration, Tournament


def username_from_email(email):
    local = email.split('@')[0].lower()
    cleaned = re.sub(r'[^a-z0-9._+-]', '', local)
    return cleaned or 'captain'


def unique_username(base):
    candidate = base
    counter = 2
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f'{base}{counter}'
        counter += 1
    return candidate


def split_display_name(name):
    first, _, last = name.partition(' ')
    return first, last


class Command(BaseCommand):
    help = (
        'Create the supplied captain accounts, teams, players and the two '
        'demonstration tournaments. The command is safe to run more than once.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--credentials',
            default=str(Path(settings.BASE_DIR) / 'arenaz_credentials.private.json'),
            help='Optional JSON file that maps an email address to an initial password.',
        )
        parser.add_argument(
            '--report',
            default='',
            help='Optional path for a private credentials report file.',
        )

    def handle(self, *args, **options):
        passwords = self.read_passwords(options['credentials'])
        rows = []
        with transaction.atomic():
            accounts = {}
            for entry in TEAM_SEED:
                user, created = self.ensure_user(entry['captain'], entry['email'], passwords)
                accounts[entry['email'].lower()] = user
                team = self.ensure_team(entry, user)
                self.ensure_roster(entry, team, user)
                rows.append(
                    {
                        'team': entry['name'],
                        'captain': entry['captain'],
                        'username': user.username,
                        'email': user.email,
                        'account': 'created' if created else 'reused',
                        'team_status': 'created' if team else 'reused',
                        'roster': (
                            f'{team.starting_count}/{team.game.team_size} starters'
                            f' + {team.substitute_count} sub'
                        ),
                        'complete': 'yes' if team.is_eligible() else 'no',
                    },
                )
            self.ensure_street_fighter(accounts, rows)
            organizer = self.ensure_organizer()
            overwatch = self.ensure_tournament(organizer, OVERWATCH_TOURNAMENT, 'Overwatch')
            street = self.ensure_tournament(organizer, STREET_FIGHTER_TOURNAMENT, 'Street Fighter')

        self.report_tournament(overwatch)
        self.report_tournament(street)
        self.report_accounts(rows)
        if options['report']:
            self.write_report(rows, Path(options['report']), passwords)

    def read_passwords(self, path):
        try:
            with open(path, encoding='utf-8') as handle:
                data = json.load(handle)
        except FileNotFoundError:
            self.stdout.write(self.style.WARNING(
                f'No credentials file at {path}. New accounts get a random password.',
            ))
            return {}
        except (OSError, ValueError) as error:
            self.stdout.write(self.style.WARNING(f'Cannot read the credentials file: {error}'))
            return {}
        return {key.lower(): value for key, value in data.items() if value}

    def ensure_user(self, display_name, email, passwords):
        user = User.objects.filter(email__iexact=email).first()
        created = False
        if user is None:
            password = passwords.get(email.lower()) or secrets.token_urlsafe(12)
            user = User.objects.create_user(
                username=unique_username(username_from_email(email)),
                email=email,
                password=password,
            )
            created = True
        first, last = split_display_name(display_name)
        changed = []
        if not user.first_name:
            user.first_name = first
            changed.append('first_name')
        if not user.last_name and last:
            user.last_name = last
            changed.append('last_name')
        if changed:
            user.save(update_fields=changed)
        if not hasattr(user, 'profile'):
            Profile.objects.create(user=user, role=Profile.CAPTAIN)
        return user, created

    def ensure_team(self, entry, user):
        game = Game.objects.filter(name=entry['game']).first()
        if game is None:
            game = Game.objects.create(name=entry['game'], team_size=5)
        team, created = Team.objects.get_or_create(
            name=entry['name'],
            game=game,
            defaults={'captain': user},
        )
        if not created and team.captain_id != user.id:
            self.stdout.write(self.style.WARNING(
                f'{team.name} already belongs to {team.captain.username}. The captain is unchanged.',
            ))
        return team

    def ensure_roster(self, entry, team, user):
        captain_entry = team.players.filter(linked_user=user).first()
        if captain_entry is None:
            captain_entry, _ = Player.objects.get_or_create(
                team=team,
                in_game_name=entry['captain'],
                defaults={'linked_user': user, 'is_substitute': False},
            )
        changed = []
        if captain_entry.linked_user_id != user.id:
            captain_entry.linked_user = user
            changed.append('linked_user')
        if captain_entry.is_substitute:
            captain_entry.is_substitute = False
            changed.append('is_substitute')
        if changed:
            captain_entry.save(update_fields=changed)
        for name in entry['starters']:
            Player.objects.get_or_create(
                team=team,
                in_game_name=name,
                defaults={'is_substitute': False},
            )
        for name in entry['substitutes']:
            if team.players.filter(is_substitute=True).exclude(in_game_name=name).exists():
                continue
            Player.objects.get_or_create(
                team=team,
                in_game_name=name,
                defaults={'is_substitute': True},
            )

    def ensure_street_fighter(self, accounts, rows):
        game = Game.objects.filter(name='Street Fighter').first()
        if game is None:
            game = Game.objects.create(name='Street Fighter', team_size=1)
        for participant in STREET_FIGHTER_PARTICIPANTS:
            owner = accounts.get(participant['owner'].lower())
            if owner is None:
                owner = User.objects.filter(email__iexact=participant['owner']).first()
            if owner is None:
                continue
            team, created = Team.objects.get_or_create(
                name=participant['name'],
                game=game,
                defaults={'captain': owner},
            )
            Player.objects.get_or_create(
                team=team,
                in_game_name=participant['name'],
                defaults={'is_substitute': False},
            )
            rows.append(
                {
                    'team': f'{participant["name"]} (individual)',
                    'captain': participant['name'],
                    'username': owner.username,
                    'email': owner.email,
                    'account': 'reused',
                    'team_status': 'created' if created else 'reused',
                    'roster': f'{team.starting_count}/{game.team_size} starters',
                    'complete': 'yes' if team.is_eligible() else 'no',
                },
            )

    def ensure_organizer(self):
        organizer = User.objects.filter(is_superuser=True).order_by('pk').first()
        if organizer is not None:
            return organizer
        organizer = User.objects.filter(profile__role=Profile.ORGANIZER).order_by('pk').first()
        if organizer is not None:
            return organizer
        organizer, _ = self.ensure_user('ArenaZ Organizer', 'organizer2026@example.com', {})
        organizer.is_staff = True
        organizer.save(update_fields=['is_staff'])
        Profile.objects.filter(user=organizer).update(role=Profile.ORGANIZER)
        return organizer

    def ensure_tournament(self, organizer, data, game_name):
        game = Game.objects.get(name=game_name)
        tournament = Tournament.objects.filter(name=data['name']).first()
        if tournament is None:
            tournament = Tournament.objects.create(
                name=data['name'],
                game=game,
                organizer=organizer,
                maximum_teams=data['maximum_teams'],
                membership=data['membership'],
                is_demonstration=data['is_demonstration'],
            )
        else:
            changed = []
            if tournament.game_id != game.id:
                changed.append('game')
                tournament.game = game
            if tournament.organizer_id != organizer.id:
                changed.append('organizer')
                tournament.organizer = organizer
            if tournament.membership != data['membership']:
                changed.append('membership')
                tournament.membership = data['membership']
            if not tournament.is_demonstration:
                changed.append('is_demonstration')
                tournament.is_demonstration = True
            if not tournament.has_bracket and tournament.maximum_teams < data['maximum_teams']:
                changed.append('maximum_teams')
                tournament.maximum_teams = data['maximum_teams']
            if changed:
                tournament.save(update_fields=changed)

        if not tournament.has_bracket:
            eligible = [team for team in Team.objects.filter(game=game) if team.is_eligible()]
            for team in eligible:
                Registration.objects.get_or_create(
                    tournament=tournament,
                    team=team,
                    defaults={'status': Registration.APPROVED},
                )
            if tournament.status in (Tournament.DRAFT, Tournament.REGISTRATION_OPEN):
                tournament.status = Tournament.REGISTRATION_CLOSED
                tournament.save(update_fields=['status'])
            try:
                generate_bracket(tournament)
            except ValueError as error:
                self.stdout.write(self.style.WARNING(f'{tournament.name}: {error}'))
        self.simulate(tournament)
        return tournament

    def simulate(self, tournament):
        if tournament.status == Tournament.COMPLETED:
            return
        for _ in range(200):
            match = (
                tournament.matches.filter(status=Match.READY)
                .order_by('round_number', 'match_number')
                .first()
            )
            if match is None:
                break
            seed = f'{tournament.pk}|{tournament.name}|{match.round_number}|{match.match_number}'
            digest = hashlib.sha256(seed.encode('utf-8')).digest()
            loser_score = digest[1] % 3
            if digest[0] % 2 == 0:
                record_result(match, 3, loser_score)
            else:
                record_result(match, loser_score, 3)
            tournament.refresh_from_db()

    def report_tournament(self, tournament):
        matches = tournament.matches.all()
        played = matches.filter(status=Match.COMPLETED).count()
        byes = matches.filter(status=Match.BYE).count()
        champion = tournament.champion.name if tournament.champion else 'none'
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(tournament.name))
        self.stdout.write(
            f'  game: {tournament.game.name} | status: {tournament.get_status_display()}'
            f' | entries: {tournament.approved_count}/{tournament.maximum_teams}'
            f' | matches: {matches.count()} ({played} played, {byes} byes)'
        )
        self.stdout.write(f'  champion: {champion}')

    def report_accounts(self, rows):
        self.stdout.write('')
        self.stdout.write('TEAM AND CAPTAIN REPORT')
        for row in rows:
            self.stdout.write(
                f'  {row["team"]}: captain {row["captain"]} | {row["username"]} | '
                f'{row["email"]} | account {row["account"]} | team {row["team_status"]} | '
                f'{row["roster"]} | complete {row["complete"]}'
            )

    def write_report(self, rows, path, passwords):
        lines = [
            'ArenaZ captain accounts - private file',
            'Keep this file out of the public release.',
            'Each captain can change the initial password in Account settings.',
            '',
            'team | captain | username | email | initial password',
        ]
        for row in rows:
            password = passwords.get(row['email'].lower(), '(generated by the seed command)')
            lines.append(
                f'{row["team"]} | {row["captain"]} | {row["username"]} | '
                f'{row["email"]} | {password}',
            )
        try:
            path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        except OSError as error:
            self.stdout.write(self.style.WARNING(f'Cannot write the report file: {error}'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Report written to {path}'))
