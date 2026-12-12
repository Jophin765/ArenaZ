from django.db.models import Max

from .models import Match, Registration, Tournament


def ordinal(number):
    if 10 <= number % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')
    return f'{number}{suffix}'


def placement_band(lowest, total_participants):
    """Calculate placement range based on actual participants, not bracket capacity.
    
    Uses actual participant count to determine placement ranges.
    Example: 12 participants -> 9th-12th, not 9th-16th.
    """
    if lowest == 1:
        return 1, 1, 'Champion'
    if lowest == 2:
        return 2, 2, 'Runner-up'
    if lowest <= 4:
        return 3, 4, '3rd-4th'
    if lowest <= 8:
        return 5, 8, '5th-8th'
    # Use actual participants, not bracket capacity
    high = min(lowest * 2 - 1, total_participants)
    if high <= 16:
        return 9, high, f'9th-{ordinal(high)}'
    if high <= 32:
        return 17, high, f'17th-{ordinal(high)}'
    return lowest, highest, ordinal(lowest)


def earned_points(tournament, exclude_match=None):
    totals = {}
    matches = tournament.matches.filter(status=Match.COMPLETED)
    if exclude_match is not None:
        matches = matches.exclude(pk=exclude_match)
    for match in matches:
        if match.team_a_id and match.score_a is not None:
            totals[match.team_a_id] = totals.get(match.team_a_id, 0) + match.score_a
        if match.team_b_id and match.score_b is not None:
            totals[match.team_b_id] = totals.get(match.team_b_id, 0) + match.score_b
    return totals


def compute_standings(tournament):
    matches = list(
        tournament.matches.select_related('team_a', 'team_b', 'winner').filter(
            status=Match.COMPLETED,
        )
    )
    teams = {}
    registrations = tournament.registrations.filter(status=Registration.APPROVED).select_related('team')
    for registration in registrations:
        teams[registration.team_id] = registration.team
    for match in matches:
        if match.team_a_id:
            teams[match.team_a_id] = match.team_a
        if match.team_b_id:
            teams[match.team_b_id] = match.team_b

    if not teams:
        return []

    highest = tournament.matches.aggregate(highest=Max('round_number'))['highest']
    rows = {}
    for team_id, team in teams.items():
        rows[team_id] = {
            'team': team,
            'points': 0,
            'wins': 0,
            'losses': 0,
            'played': 0,
            'eliminated_round': None,
            'placement_low': None,
        }

    for match in matches:
        if match.team_a_id:
            rows[match.team_a_id]['points'] += match.score_a or 0
            rows[match.team_a_id]['played'] += 1
        if match.team_b_id:
            rows[match.team_b_id]['points'] += match.score_b or 0
            rows[match.team_b_id]['played'] += 1
        if match.winner_id is None:
            continue
        rows[match.winner_id]['wins'] += 1
        loser_id = match.team_b_id if match.winner_id == match.team_a_id else match.team_a_id
        if loser_id is None:
            continue
        rows[loser_id]['losses'] += 1
        prior = rows[loser_id]['eliminated_round']
        if prior is None or match.round_number > prior:
            rows[loser_id]['eliminated_round'] = match.round_number

    total_participants = len(rows)
    
    final = tournament.status == Tournament.COMPLETED and tournament.champion_id is not None
    standings = []
    for row in rows.values():
        if tournament.champion_id and row['team'].pk == tournament.champion_id:
            row['placement_low'] = 1
            row['placement'] = 'Champion'
        elif row['eliminated_round'] and highest:
            # Use bracket-based calculation for placement band start
            # This gives the standard tournament placement (9th, 5th, 3rd, 2nd)
            band_start = 2 ** (highest - row['eliminated_round']) + 1
            low, high, text = placement_band(band_start, total_participants)
            row['placement_low'] = low
            row['placement'] = text if final else 'Eliminated'
        else:
            row['placement'] = 'In contention' if not final else 'Unplaced'
        standings.append(row)

    if final:
        standings.sort(
            key=lambda item: (
                item['placement_low'] or 99,
                -item['points'],
                -item['wins'],
                item['losses'],
                item['team'].name.lower(),
            )
        )
    else:
        standings.sort(
            key=lambda item: (
                -item['points'],
                -item['wins'],
                item['losses'],
                item['team'].name.lower(),
            )
        )
    for index, row in enumerate(standings, start=1):
        row['rank'] = index
    return standings
