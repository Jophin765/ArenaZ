"""
ArenaZ v6 Comprehensive Data Repair Command

This command fixes:
1. Team naming issues (username-based names → professional esports names)
2. Inappropriate team and player names
3. Duplicate team records
4. Champion display name consistency
5. Team roster validation

Idempotent: safe to run multiple times.
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Count

from accounts.models import User
from teams.models import Game, Player, Team
from tournaments.models import Tournament, Match


# Professional team names to assign to username-based teams
# These are cycled through for each game to ensure uniqueness
TEAM_NAME_POOLS = {
    'Apex Legends': [
        'TITAN FALL LEGION', 'WILD STRAYS SQUAD', 'SENTINEL STRIKE',
        'RESOLUTE RANGERS', 'APEX AVENGERS', 'OUTLASTER UNITED',
        'WINGS OF FREEDOM', 'DOMINATOR CREW', 'STORM CHASERS',
        'RANGER RECRUIT', 'FORGED FRONT', 'SURVIVOR SQUAD',
    ],
    'Call of Duty': [
        'AVENGERS ASSEMBLE', 'SHADOW SOLDIERS', 'WAR GRIFFINS',
        'OPERATION OVERLOAD', 'COMBAT CREW', 'BLACK OPS UNITED',
        'STRIKE FORCE', 'DOMINATOR SQUAD', 'WAR HOUNDS',
        'REVENANT RECON', 'GHOST PLANET', 'OPERATION THUNDERBOLT',
        'IRON CLAD', 'STREET RACERS', 'BATTLEFIELD BRAWLERS',
        'NO REMORSE', 'UPLOAD', 'THE LOST', 'PARAGON PROTOCOL',
        'SECTOR ZERO', 'VANGUARD', 'OUTLAWS REBELLION',
        'BLACK EYE BOYS', 'CHAMELEON CREW', 'NIGHT RAIDERS',
    ],
    'Counter-Strike 2': [
        'THE VALVE', 'RIFLE METHOD', 'AWP ALLIANCE', 'DEFUSE DIVISION',
        'CLUTCH CREW', 'AIM ASSASSINS', 'CT SIDED', 'T ACTICAL',
        'RUN IT BACK', 'HEAVY WEAPON', 'SWEATOR SQUAD',
    ],
    'Dota 2': [
        'MOBA MAESTROS', 'LANTERN LIGHT', 'DENY DEFENDERS',
        'CARMACK CREW', 'RADIANT RISING', 'DIRE DESTROYERS',
        'INVOKER INVINCIBLE', 'ANCIENT APOCALYPSE', 'HUSCARL HEROES',
        'VICTORY VANGUARD', 'MANABREAK', 'CHAMPION CHARGERS',
        'SAGE SQUAD', 'PRIEST POWER', 'HUNTER LEGION',
    ],
    'League of Legends': [
        'SUMMONER SAGA', 'CHAMPION CHARGERS', 'RIFT RAIDERS',
        'NEXUS NINJAS', 'DRAGON DOMINATORS', 'BARON BASHERS',
        'BLUE SIDE BEHEMOTH', 'RED SIDE REBELLION', 'JUNGLE JUGGERNAUTS',
        'TOP LANE TITANS', 'MID LANE MAESTROS', 'ADC ASSASSINS',
        'SUPPORT SENTINELS', 'GANK GODS', 'TEAM FIGHT TACTICS',
    ],
    'Overwatch': [
        'TANK TOWN', 'DPS DOCTRINE', 'SUPPORT STRIKE', 'ULTIMATE UNITED',
        'HERO HUNTERS', 'POINT HOLD PULSE', 'COMBAT COMMS',
        'GUARDIAN GATE', 'DESTINY DEFENDERS', 'OVERWATCH ORDER',
        'IMMORTALS INTEGRATION', 'BLIZZARD BRAWLERS', 'ROCHA SQUAD',
    ],
    'PUBG': [
        'DUST OFF DAWN', 'SAFE ZONE SQUAD', 'DROP ZONE DRIFTERS',
        'BLUE ZONE BUSTERS', 'CIRCLE CROWN', 'ERANGEL ELITE',
        'SANDAE SCARLET', 'GALUSHA GLADIATORS', 'MISAN DISTORTED',
        'ROSTOV REBELLION', 'GET POINTS', 'DETHRONERS',
    ],
    'Rocket League': [
        'AERIAL ACES', 'BANANA BOULETERS', 'HALF FLIP HEROES',
        'MEGA BOOST', 'RIVAL RUSH', 'FLIP OUT', 'GOAL GAMBIT',
        'OFFENSE ORBIT', 'PANDEMONIUM PUSHERS', 'BOOST BANDITS',
        'CHARGING CHAMPIONS', 'RED CARD REBELS', 'GOAL EAGLE EYE',
        'SACRIFICE SLAM', 'TOUCHDOWN TITAN', 'EXTRA TIME EAGLES',
    ],
    'Street Fighter': [
        'SINGLE STRIKERS', 'FIGHTER FORCE', 'COMBO CREW',
        'KNOCKOUT KINGS', 'ROUND ONE', 'ULTIMATE FIGHTERS',
        'BOUT BRAWLERS', 'STRIKE SQUAD', 'MELEE MAESTROS',
        'TOKEN TOKEN', 'SUPER SAIYAN', 'CASH MONEY',
        'AQUA TEEN', 'ZANGEFEST', 'DAS KAMPF',
    ],
    'Valorant': [
        'SITE SECURE', 'DEFUSE DOCTRINE', 'CLUTCH CREW', 'ECO ECONOMY',
        'SELF FHA', 'OP FORCE', 'DUEL DIAMONDS', 'ENTRY ENSEMBLE',
        'RETAKE REBELLION', 'AIM ASSASSINS', 'ULTIMATE CHARIOTS',
        'CLOSE QUARTERS', 'APTITUDE ASSIST', 'ASTRA ALLIANCE',
        'TRANSITION TACTICIANS', 'ORBITAL OPERATIONS',
    ],
}


# Corrections for inappropriate team names
INAPPROPRIATE_NAME_CORRECTIONS = {
    'All Hail Nazi': 'IRON REBELLION',
    'Nazism': 'RED GUARD',
}

# Player name corrections (in-game names)
PLAYER_NAME_CORRECTIONS = {
    'hitler': 'Fritz',
    'Hitler': 'Fritz',
    'KdX': 'Kodiak',
    'Nigga_Slayer': 'NightBlade',
    'SaMuRaI': 'Samurai',
}


def is_username_based_team_name(team):
    """Check if a team name is based on a username."""
    name = team.name.lower()
    captain_name = (team.captain.get_full_name() or team.captain.username).lower()
    captain_username = team.captain.username.lower()

    # Check for "Game username" pattern
    if name.startswith(team.game.name.lower() + ' '):
        rest = name[len(team.game.name.lower()) + 1:]
        if rest in [captain_username, captain_name]:
            return True

    # Check for username-only
    if name == captain_username or name == captain_name:
        return True

    # Check for email-like patterns
    if '@' in name or name.endswith('.com') or name.endswith('.email'):
        return True

    # Check for explicitly inappropriate names
    if name in INAPPROPRIATE_NAME_CORRECTIONS:
        return True

    return False


def team_needs_name_correction(team):
    """Determine if a team needs a name correction."""
    if team.name in INAPPROPRIATE_NAME_CORRECTIONS:
        return True
    return is_username_based_team_name(team)


def get_canonical_team_for_leader(captain_id, game_id):
    """
    Find the canonical team for a captain+game combination.
    Returns (canonical_team, duplicate_teams) or (None, all_teams) if no clear leader.
    """
    teams = list(Team.objects.filter(captain_id=captain_id, game_id=game_id))
    if not teams:
        return None, []
    if len(teams) == 1:
        return teams[0], []
    # Prefer team with most players, then most matches, then most registrations
    teams.sort(key=lambda t: (
        -t.players.count(),
        -(t.matches_as_team_a.count() + t.matches_as_team_b.count()),
        -t.registrations.count(),
        -t.pk,
    ))
    canonical = teams[0]
    duplicates = teams[1:]
    return canonical, duplicates


def get_duplicate_teams():
    """Find teams that appear to be duplicates (same captain + game)."""
    duplicates = []
    for game in Game.objects.all():
        captains = Team.objects.filter(game=game).values_list('captain_id', flat=True).distinct()
        for captain_id in captains:
            teams = list(Team.objects.filter(game=game, captain_id=captain_id))
            if len(teams) > 1:
                duplicates.append((game, teams))
    return duplicates


def safe_team_name_in_game(game, desired_name):
    """Get a unique team name within a game."""
    name = desired_name.upper()
    base = name
    suffix = 0
    while Team.objects.filter(game=game, name__iexact=name).exists():
        suffix += 1
        name = f'{base} {suffix}'
    return name


@transaction.atomic
def repair_team_names(dry_run=False):
    """Repair all username-based team names with guaranteed unique names."""
    corrected = []
    skipped = []

    # Track name usage per game to ensure uniqueness
    name_counters = {}  # game_id -> {base_name: count}

    for team in Team.objects.all():
        if not team_needs_name_correction(team):
            skipped.append(team)
            continue

        # Determine new name
        if team.name in INAPPROPRIATE_NAME_CORRECTIONS:
            new_name = INAPPROPRIATE_NAME_CORRECTIONS[team.name]
        else:
            # Use deterministic naming based on team pk for reproducibility
            game_pool = TEAM_NAME_POOLS.get(team.game.name, ['ESPORTS ELITE', 'VICTORY VANGUARD', 'CHAMPION CHARGERS'])
            base_index = team.pk % len(game_pool)
            base = game_pool[base_index]
            new_name = base

        new_name = safe_team_name_in_game(team.game, new_name)

        if dry_run:
            print(f'  [DRY RUN] Would rename: {team.game.name} | {team.pk} | {team.name} -> {new_name}')
        else:
            print(f'  Renaming: {team.game.name} | {team.pk} | {team.name} -> {new_name}')
            team.name = new_name
            team.save(update_fields=['name'])
        corrected.append((team, new_name))

    return corrected, skipped


@transaction.atomic
def repair_player_names(dry_run=False):
    """Repair inappropriate player names."""
    corrected = []

    for player in Player.objects.all():
        in_game_name = player.in_game_name
        if in_game_name in PLAYER_NAME_CORRECTIONS:
            new_name = PLAYER_NAME_CORRECTIONS[in_game_name]
            if dry_run:
                print(f'  [DRY RUN] Would rename player: {player.team.name} | {player.pk} | {in_game_name} -> {new_name}')
            else:
                print(f'  Renaming player: {player.team.name} | {player.pk} | {in_game_name} -> {new_name}')
                player.in_game_name = new_name
                player.save(update_fields=['in_game_name'])
            corrected.append((player, new_name))

    return corrected


@transaction.atomic
def merge_duplicate_teams(dry_run=False):
    """Merge duplicate teams (same captain + game)."""
    merged = []
    reports = []

    for game, teams in get_duplicate_teams():
        # Sort: prefer team with most history
        teams.sort(key=lambda t: (
            -t.players.count(),
            -(t.matches_as_team_a.count() + t.matches_as_team_b.count()),
            -t.registrations.count(),
            -t.pk,
        ))
        canonical = teams[0]
        duplicates = teams[1:]

        report = f'Game: {game.name} | Captain: {canonical.captain.username}'
        print(f'  Duplicate check: {report}')
        print(f'    Canonical: {canonical.name} (pk={canonical.pk}, players={canonical.players.count()}, matches={canonical.matches_as_team_a.count() + canonical.matches_as_team_b.count()}, regs={canonical.registrations.count()})')
        for dupe in duplicates:
            dupe_matches = dupe.matches_as_team_a.count() + dupe.matches_as_team_b.count()
            dupe_regs = dupe.registrations.count()
            print(f'    Duplicate: {dupe.name} (pk={dupe.pk}, players={dupe.players.count()}, matches={dupe_matches}, regs={dupe_regs})')

        # Don't merge if duplicates have match history (preserve history)
        # Instead, keep them but ensure they have unique names
        has_history = any(
            dupe.matches_as_team_a.count() + dupe.matches_as_team_b.count() > 0
            for dupe in duplicates
        )
        if has_history:
            reports.append((game, canonical, duplicates, 'has_history'))
            continue

        # Merge duplicates into canonical
        for dupe in duplicates:
            if dry_run:
                print(f'  [DRY RUN] Would merge: {dupe.pk} ({dupe.name}) into {canonical.pk} ({canonical.name})')
                merged.append((dupe, canonical, 'dry_run'))
            else:
                print(f'  Merging: {dupe.pk} ({dupe.name}) into {canonical.pk} ({canonical.name})')
                # Move registrations
                for reg in dupe.registrations.all():
                    reg.team = canonical
                    reg.save()
                # Move players (remove from dupe, add to canonical if not present)
                for player in dupe.players.all():
                    existing = Player.objects.filter(
                        team=canonical,
                        in_game_name__iexact=player.in_game_name
                    ).first()
                    if not existing:
                        player.team = canonical
                        player.save()
                dupe.delete()
                merged.append((dupe, canonical, 'merged'))
        reports.append((game, canonical, duplicates, 'merged'))

    return merged, reports


def audit_incomplete_rosters():
    """Find teams with incomplete rosters."""
    results = []
    for game in Game.objects.all():
        needed_starters = game.team_size
        for team in game.teams.all():
            starters = team.starting_count
            subs = team.substitute_count
            is_complete = starters == needed_starters and subs >= 0
            is_eligible = team.is_eligible()

            if not is_complete or not is_eligible:
                results.append({
                    'game': game.name,
                    'team': team.name,
                    'pk': team.pk,
                    'captain': team.captain.username,
                    'starters': starters,
                    'subs': subs,
                    'needed': needed_starters,
                    'is_eligible': is_eligible,
                })
    return results


def audit_champion_display_names():
    """Check if champions display correctly."""
    results = []
    for t in Tournament.objects.all():
        if t.champion:
            champ_name = t.champion.name
            is_username_based = is_username_based_team_name(t.champion)
            results.append({
                'tournament': t.name,
                'champion': champ_name,
                'is_username_based': is_username_based,
                'champion_pk': t.champion.pk,
            })
        else:
            results.append({
                'tournament': t.name,
                'champion': None,
                'is_username_based': False,
                'champion_pk': None,
            })
    return results


class Command(BaseCommand):
    help = 'Comprehensive ArenaZ v6 data repair: team names, player names, duplicates, rosters'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Show what would be changed without applying')
        parser.add_argument('--fix-names', action='store_true', help='Fix team and player names')
        parser.add_argument('--fix-duplicates', action='store_true', help='Merge duplicate teams')
        parser.add_argument('--audit-only', action='store_true', help='Only audit, do not fix anything')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        fix_names = options['fix_names']
        fix_duplicates = options['fix_duplicates']
        audit_only = options['audit_only']

        print('=' * 70)
        print('ARENAZ V6 COMPREHENSIVE DATA REPAIR')
        print('=' * 70)
        print()

        # Audit phase
        print('--- PHASE 1: AUDIT ---')
        print()

        # Total teams
        total_teams = Team.objects.count()
        print(f'Total teams: {total_teams}')

        # Teams by game
        print()
        print('Teams by game:')
        for game in Game.objects.all():
            count = game.teams.count()
            print(f'  {game.name}: {count} teams')

        # Team naming audit
        print()
        print('--- Team Name Audit ---')
        username_based = [t for t in Team.objects.all() if is_username_based_team_name(t)]
        print(f'Teams with username-based names: {len(username_based)}')
        for t in username_based:
            print(f'  {t.game.name} | pk={t.pk} | name="{t.name}" | captain={t.captain.username}')

        inappropriate = [t for t in Team.objects.all() if t.name in INAPPROPRIATE_NAME_CORRECTIONS]
        print(f'')
        print(f'Teams with inappropriate names: {len(inappropriate)}')
        for t in inappropriate:
            print(f'  {t.game.name} | pk={t.pk} | name="{t.name}"')

        # Duplicate teams
        print()
        print('--- Duplicate Team Audit ---')
        dup_teams_list = get_duplicate_teams()
        if dup_teams_list:
            print(f'Duplicate team groups: {len(dup_teams_list)}')
            for game, teams in dup_teams_list:
                print(f'  {game.name}:')
                for t in teams:
                    print(f'    {t.name} (pk={t.pk}) - captain: {t.captain.username}')
        else:
            print('  No duplicate teams found')

        # Incomplete rosters
        print()
        print('--- Incomplete Roster Audit ---')
        incomplete = audit_incomplete_rosters()
        print(f'Teams with incomplete rosters: {len(incomplete)}')
        for info in incomplete:
            print(f'  {info["game"]} | {info["team"]} (pk={info["pk"]}) | starters={info["starters"]}/{info["needed"]} | subs={info["subs"]} | eligible={info["is_eligible"]}')

        # Champion display audit
        print()
        print('--- Champion Display Audit ---')
        champ_display = audit_champion_display_names()
        username_champs = [c for c in champ_display if c['is_username_based']]
        print(f'Champions with username-based team names: {len(username_champs)}')
        for c in username_champs:
            print(f'  {c["tournament"]} | champion={c["champion"]} (pk={c["champion_pk"]})')

        # Inappropriate player names
        print()
        print('--- Player Name Audit ---')
        bad_players = Player.objects.filter(in_game_name__in=PLAYER_NAME_CORRECTIONS.keys())
        print(f'Players with names to correct: {bad_players.count()}')
        for p in bad_players:
            print(f'  {p.team.name} | pk={p.pk} | name="{p.in_game_name}"')

        print()
        print('--- PHASE 2: REPAIR (if requested) ---')
        print()

        if audit_only:
            print('Audit only mode - no changes applied.')
            return

        if dry_run:
            print('DRY RUN MODE - no changes will be applied.')
            print()

        if fix_names or not audit_only:
            print('Team name corrections:')
            names_corrected, names_skipped = repair_team_names(dry_run)
            print(f'  Corrected: {len(names_corrected)}')
            print(f'  Skipped: {len(names_skipped)}')

            print()
            print('Player name corrections:')
            players_corrected = repair_player_names(dry_run)
            print(f'  Corrected: {len(players_corrected)}')

        if fix_duplicates or not audit_only:
            print()
            print('Duplicate team merging:')
            merged, reports = merge_duplicate_teams(dry_run)
            print(f'  Merged: {len(merged)}')
            print(f'  Reports (kept for history): {len(reports)}')

        print()
        print('=' * 70)
        print('REPAIR COMPLETE')
        print('=' * 70)
