import unicodedata

from django.core.management.base import BaseCommand
from django.db import transaction

from teams.models import Game, Player, Team


def normalise(value):
    text = unicodedata.normalize('NFKD', value or '')
    return ''.join(character for character in text.lower() if character.isalnum())


def audit_team(team):
    captain = team.captain
    info = {
        'team': team,
        'captain': captain,
        'players': list(team.players.order_by('pk')),
        'starting_count': team.starting_count,
        'substitute_count': team.substitute_count,
        'captain_display': captain.get_full_name() or captain.username,
        'note': '',
        'player': None,
        'new_name': '',
        'candidates': [],
    }
    linked = [player for player in info['players'] if player.linked_user_id == captain.pk]
    if len(linked) == 1:
        info['action'] = 'ok'
        info['player'] = linked[0]
        return info
    if len(linked) > 1:
        info['action'] = 'conflict'
        info['note'] = 'More than one player is linked to the captain.'
        return info

    keys = {normalise(captain.username)}
    display = captain.get_full_name()
    if display:
        keys.add(normalise(display))
    keys.discard('')
    candidates = [
        player for player in info['players'] if normalise(player.in_game_name) in keys
    ]
    info['candidates'] = candidates
    if len(candidates) > 1:
        info['action'] = 'ambiguous'
        info['note'] = 'Several players could represent the captain.'
        return info
    if len(candidates) == 1:
        player = candidates[0]
        if player.is_substitute:
            info['action'] = 'conflict'
            info['note'] = f'Player {player.in_game_name!r} is a substitute. The captain must start.'
            return info
        info['action'] = 'link'
        info['player'] = player
        return info

    if info['starting_count'] >= team.game.team_size:
        info['action'] = 'capacity'
        info['note'] = (
            f'The roster already has {info["starting_count"]} of '
            f'{team.game.team_size} starting slots. There is no free slot for the captain.'
        )
        return info
    new_name = captain.get_full_name() or captain.username
    if team.players.filter(in_game_name__iexact=new_name).exists():
        info['action'] = 'conflict'
        info['note'] = f'The name {new_name!r} is already used in this team.'
        return info
    info['action'] = 'create'
    info['new_name'] = new_name
    return info


class Command(BaseCommand):
    help = (
        'Link the captain account to a captain player record for legacy teams '
        'created before the captain-linked roster architecture. Safe to run '
        'more than once. Read-only with --dry-run.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--game',
            default='Valorant',
            help='Game name to repair. Default: Valorant.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show the proposed changes and write nothing.',
        )
        parser.add_argument(
            '--link',
            action='append',
            default=[],
            metavar='TEAM_ID=PLAYER_ID',
            help='Link one chosen player to the captain of a team. Repeatable.',
        )
        parser.add_argument(
            '--report',
            default='',
            help='Optional path for a plain text audit report.',
        )

    def handle(self, *args, **options):
        game = Game.objects.filter(name__iexact=options['game']).first()
        if game is None:
            self.stderr.write(self.style.ERROR(f'No game named {options["game"]!r}.'))
            return
        teams = list(
            Team.objects.filter(game=game).select_related('game', 'captain').order_by('name'),
        )
        overrides = self.parse_links(options['link'])
        rows = [audit_team(team) for team in teams]
        self.apply_overrides(rows, overrides)

        dry_run = options['dry_run']
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'Legacy captain repair - {game.name}'))
        self.stdout.write(f'Teams: {len(rows)}')
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN. No database change is made.'))
        self.stdout.write('')

        for index, row in enumerate(rows, start=1):
            self.print_row(index, len(rows), row)

        if dry_run:
            self.print_summary(rows)
            if options['report']:
                self.write_report(rows, options['report'], dry_run)
            return

        linked = 0
        created = 0
        try:
            with transaction.atomic():
                for row in rows:
                    if row['action'] == 'link':
                        player = Player.objects.select_for_update().get(pk=row['player'].pk)
                        player.linked_user = row['captain']
                        player.is_substitute = False
                        player.save(update_fields=['linked_user', 'is_substitute'])
                        linked += 1
                    elif row['action'] == 'create':
                        Player.objects.create(
                            team=row['team'],
                            in_game_name=row['new_name'],
                            is_substitute=False,
                            linked_user=row['captain'],
                        )
                        created += 1
        except Exception as error:
            self.stderr.write(self.style.ERROR(f'Repair failed and was rolled back: {error}'))
            raise
        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(f'Applied: {linked} linked, {created} created.'),
        )
        self.print_summary(rows)
        if options['report']:
            self.write_report(rows, options['report'], dry_run)

    def parse_links(self, values):
        overrides = {}
        for value in values:
            try:
                team_id, player_id = value.split('=')
                overrides[int(team_id)] = int(player_id)
            except ValueError:
                raise SystemExit(f'Bad --link value {value!r}. Use TEAM_ID=PLAYER_ID.')
        return overrides

    def apply_overrides(self, rows, overrides):
        by_id = {row['team'].pk: row for row in rows}
        for team_id, player_id in overrides.items():
            row = by_id.get(team_id)
            if row is None:
                self.stderr.write(self.style.ERROR(f'Team {team_id} is not in this game.'))
                continue
            player = next((item for item in row['players'] if item.pk == player_id), None)
            if player is None:
                self.stderr.write(
                    self.style.ERROR(f'Player {player_id} is not in team {team_id}.'),
                )
                continue
            if player.is_substitute:
                self.stderr.write(
                    self.style.ERROR(f'Player {player_id} is a substitute. Pick a starter.'),
                )
                continue
            row['action'] = 'link'
            row['player'] = player
            row['note'] = 'Chosen with --link.'

    def print_row(self, index, total, row):
        team = row['team']
        captain = row['captain']
        self.stdout.write(
            f'[{index}/{total}] {team.name} (team {team.pk}) - captain '
            f'{captain.username} (user {captain.pk})',
        )
        if row['action'] == 'ok':
            self.stdout.write(
                f'    OK. Player {row["player"].pk} {row["player"].in_game_name!r} '
                'is already linked.',
            )
        elif row['action'] == 'link':
            self.stdout.write(
                self.style.SUCCESS(
                    f'    LINK player {row["player"].pk} {row["player"].in_game_name!r} '
                    f'to user {captain.pk} ({captain.username}).',
                ),
            )
        elif row['action'] == 'create':
            self.stdout.write(
                self.style.SUCCESS(
                    f'    CREATE starter {row["new_name"]!r} and link it to user '
                    f'{captain.pk} ({captain.username}).',
                ),
            )
        else:
            self.stdout.write(self.style.WARNING(f'    SKIP ({row["action"]}): {row["note"]}'))
            if row['candidates']:
                names = ', '.join(
                    f'{player.pk} {player.in_game_name!r}' for player in row['candidates']
                )
                self.stdout.write(f'    Candidates: {names}')
        if row['note'] and row['action'] in ('link', 'create'):
            self.stdout.write(f'    Note: {row["note"]}')
        self.stdout.write('')

    def print_summary(self, rows):
        counts = {}
        for row in rows:
            counts[row['action']] = counts.get(row['action'], 0) + 1
        self.stdout.write('Summary')
        for action in ('ok', 'link', 'create', 'ambiguous', 'capacity', 'conflict'):
            if counts.get(action):
                self.stdout.write(f'  {action}: {counts[action]}')
        pending = counts.get('ambiguous', 0) + counts.get('capacity', 0) + counts.get('conflict', 0)
        if pending:
            self.stdout.write(
                self.style.WARNING(
                    f'  {pending} team(s) need a decision. Use --link TEAM_ID=PLAYER_ID.',
                ),
            )
        self.stdout.write('')

    def write_report(self, rows, path, dry_run):
        lines = [
            'ArenaZ legacy captain repair report',
            f'Mode: {"dry run" if dry_run else "applied"}',
            '',
            'team_id | team | captain_id | captain | action | detail',
        ]
        for row in rows:
            detail = row['note'] or ''
            if row['action'] == 'link':
                detail = f'player {row["player"].pk} {row["player"].in_game_name}'
            elif row['action'] == 'create':
                detail = f'new starter {row["new_name"]}'
            elif row['action'] == 'ok':
                detail = f'player {row["player"].pk} {row["player"].in_game_name}'
            lines.append(
                f'{row["team"].pk} | {row["team"].name} | {row["captain"].pk} | '
                f'{row["captain"].username} | {row["action"]} | {detail}',
            )
        try:
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('\n'.join(lines) + '\n')
        except OSError as error:
            self.stderr.write(self.style.ERROR(f'Cannot write the report: {error}'))
        else:
            self.stdout.write(f'Report written to {path}')
