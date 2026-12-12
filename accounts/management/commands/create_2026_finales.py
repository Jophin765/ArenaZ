import hashlib
import random

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Profile
from teams.models import Game, Player, Team
from tournaments.bracket import generate_bracket, record_result
from tournaments.models import Match, Registration, Tournament

SCORES = [(3, 0), (3, 1), (3, 2), (2, 3), (1, 3), (0, 3), (3, 1), (2, 3)]


def game_rng(game_name):
    digest = hashlib.sha256(game_name.encode('utf-8')).digest()
    return random.Random(int.from_bytes(digest[:8], 'big'))


def tournament_name_for(game):
    return f'{game.name.title()} ArenaZ Finale 2026'


def eligible_teams(game):
    return [team for team in Team.objects.filter(game=game) if team.is_eligible()]


def ensure_team_roster(team):
    """Top up a team roster to the game size. Return True when eligible."""
    game = team.game
    if team.starting_count > game.team_size:
        return False
    captain_name = team.captain.get_full_name() or team.captain.username
    if team.starting_count == 0:
        Player.objects.create(
            team=team,
            in_game_name=captain_name,
            linked_user=team.captain,
        )
    slot = team.starting_count
    while team.starting_count < game.team_size:
        slot += 1
        name = f'{team.captain.username} #{slot}'
        if team.players.filter(in_game_name__iexact=name).exists():
            continue
        Player.objects.create(team=team, in_game_name=name)
    return team.is_eligible()


def collect_teams(game, count, rng, create_missing):
    teams = eligible_teams(game)
    rng.shuffle(teams)
    selected = teams[:count]
    if len(selected) >= count or not create_missing:
        return selected[:count]

    captains = list(
        User.objects.filter(profile__role=Profile.CAPTAIN).order_by('pk')
    )
    rng.shuffle(captains)
    chosen_ids = {team.pk for team in selected}
    for captain in captains:
        if len(selected) >= count:
            break
        team = Team.objects.filter(game=game, captain=captain).first()
        if team is None:
            team = Team.objects.create(
                name=f'{game.name.title()} {captain.username}',
                game=game,
                captain=captain,
            )
        if team.pk in chosen_ids:
            continue
        if ensure_team_roster(team):
            selected.append(team)
            chosen_ids.add(team.pk)
    return selected


def complete_bracket(tournament, rng):
    """Play every ready match once. Completed results are never overwritten."""
    tournament.refresh_from_db()
    guard = 0
    while guard < 500:
        guard += 1
        match = (
            tournament.matches.filter(status=Match.READY)
            .order_by('round_number', 'match_number')
            .first()
        )
        if match is None:
            break
        score_a, score_b = rng.choice(SCORES)
        record_result(match, score_a, score_b)
        tournament.refresh_from_db()
    tournament.refresh_from_db()
    return tournament


def create_tournament(game, organizer, rng, create_missing):
    name = tournament_name_for(game)
    count = rng.choice([4, 8, 12, 16])
    teams = collect_teams(game, count, rng, create_missing)
    if len(teams) < 2:
        return None, f'only {len(teams)} usable team(s)'

    tournament = Tournament.objects.create(
        name=name,
        game=game,
        organizer=organizer,
        maximum_teams=len(teams),
        membership=Tournament.FREE,
        status=Tournament.DRAFT,
        is_demonstration=False,
    )
    for team in teams:
        Registration.objects.create(
            tournament=tournament,
            team=team,
            status=Registration.APPROVED,
        )
    generate_bracket(tournament)
    complete_bracket(tournament, rng)
    tournament.refresh_from_db()
    return tournament, ''


class Command(BaseCommand):
    help = (
        'Create one completed ArenaZ Finale 2026 tournament per existing '
        'game. Safe to run again: existing finales are kept.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--organizer-user', default='arenaz_admin')
        parser.add_argument('--create-teams', action='store_true')
        parser.add_argument('--force', action='store_true')

    def handle(self, *args, **options):
        organizer = User.objects.filter(
            username=options['organizer_user']
        ).first()
        if organizer is None:
            self.stdout.write(self.style.ERROR(
                f"Organizer {options['organizer_user']} not found."
            ))
            return

        created = skipped = failed = 0
        for game in Game.objects.order_by('name'):
            name = tournament_name_for(game)
            rng = game_rng(game.name)
            existing = Tournament.objects.filter(name=name).first()
            if existing is not None and not options['force']:
                before = existing.matches.filter(
                    status__in=[Match.PENDING, Match.READY, Match.STARTED]
                ).count()
                complete_bracket(existing, rng)
                existing.refresh_from_db()
                self.stdout.write(
                    f'Kept {name} '
                    f'(champion: {existing.champion}, finished {before} match(es))'
                )
                skipped += 1
                continue
            try:
                with transaction.atomic():
                    if existing is not None:
                        existing.delete()
                    tournament, reason = create_tournament(
                        game, organizer, rng, options['create_teams']
                    )
                    if tournament is None:
                        raise ValueError(reason)
                    self.stdout.write(self.style.SUCCESS(
                        f'Created {tournament.name}: '
                        f'{tournament.approved_count} teams/participants, '
                        f'{tournament.matches.count()} matches, '
                        f'champion {tournament.champion}'
                    ))
                    created += 1
            except Exception as error:  # keep other games untouched on failure
                failed += 1
                self.stdout.write(self.style.ERROR(f'{name}: {error}'))

        self.stdout.write(self.style.SUCCESS(
            f'Done: {created} created, {skipped} kept, {failed} failed.'
        ))
