import json
import math

from django.db import transaction
from django.db.models import Max

from .models import Match, Tournament
from .standings import earned_points


def next_power_of_two(value):
    size = 1
    while size < value:
        size *= 2
    return size


def lineup_snapshot(team):
    if team is None:
        return ''
    names = list(team.starting_players.values_list('in_game_name', flat=True))
    return json.dumps(names)


def advance_winner(match, winner):
    total_rounds = Match.objects.filter(tournament=match.tournament).aggregate(
        highest=Max('round_number'),
    )['highest']
    if match.round_number >= total_rounds:
        match.tournament.champion = winner
        match.tournament.status = Tournament.COMPLETED
        match.tournament.save(update_fields=['champion', 'status'])
        return
    next_match = Match.objects.get(
        tournament=match.tournament,
        round_number=match.round_number + 1,
        match_number=(match.match_number + 1) // 2,
    )
    if match.match_number % 2 == 1:
        next_match.team_a = winner
    else:
        next_match.team_b = winner
    if next_match.team_a is not None and next_match.team_b is not None:
        next_match.status = Match.READY
    next_match.save(update_fields=['team_a', 'team_b', 'status'])


def generate_bracket(tournament):
    if Match.objects.filter(tournament=tournament).exists():
        raise ValueError('This tournament already has a bracket.')
    if tournament.status == Tournament.REGISTRATION_OPEN:
        raise ValueError('Close registration before you generate the bracket.')
    if tournament.status not in (Tournament.DRAFT, Tournament.REGISTRATION_CLOSED):
        raise ValueError('The bracket can start only after registration closes.')
    teams = list(
        tournament.approved_registrations.select_related('team').order_by('registered_at', 'pk'),
    )
    teams = [registration.team for registration in teams]
    if len(teams) < 2:
        raise ValueError('At least two approved teams are needed.')

    with transaction.atomic():
        size = next_power_of_two(len(teams))
        byes = size - len(teams)
        rounds = int(math.log2(size))
        first_round_matches = size // 2
        remaining = teams[byes:]
        first_round_pairs = []
        for index in range(first_round_matches):
            if index < byes:
                first_round_pairs.append((teams[index], None))
            else:
                first_round_pairs.append((remaining[0], remaining[1]))
                remaining = remaining[2:]

        bye_winners = []
        for index, (team_a, team_b) in enumerate(first_round_pairs, start=1):
            if team_b is None:
                match = Match.objects.create(
                    tournament=tournament,
                    round_number=1,
                    match_number=index,
                    team_a=team_a,
                    team_b=None,
                    winner=team_a,
                    status=Match.BYE,
                )
                bye_winners.append(match)
            else:
                Match.objects.create(
                    tournament=tournament,
                    round_number=1,
                    match_number=index,
                    team_a=team_a,
                    team_b=team_b,
                    status=Match.READY,
                )

        for round_number in range(2, rounds + 1):
            matches_in_round = size // (2 ** round_number)
            for match_number in range(1, matches_in_round + 1):
                Match.objects.create(
                    tournament=tournament,
                    round_number=round_number,
                    match_number=match_number,
                    status=Match.PENDING,
                )

        for match in bye_winners:
            advance_winner(match, match.team_a)

        tournament.status = Tournament.ONGOING
        tournament.save(update_fields=['status'])


def record_result(match, score_a, score_b, tiebreak_team=None, tiebreak_note=''):
    if score_a is None or score_b is None:
        raise ValueError('Enter both scores.')
    if score_a < 0 or score_b < 0:
        raise ValueError('Scores cannot be negative.')
    if match.status == Match.COMPLETED:
        raise ValueError('This match already has a result.')
    if match.status == Match.BYE:
        raise ValueError('A bye match does not take a score.')
    if match.status == Match.PENDING:
        raise ValueError('The match is not ready. Both teams must be known first.')
    if match.team_a is None or match.team_b is None:
        raise ValueError('Both teams must be known before you enter a score.')

    note = ''
    if score_a > score_b:
        winner = match.team_a
    elif score_b > score_a:
        winner = match.team_b
    else:
        totals = earned_points(match.tournament, exclude_match=match.pk)
        points_a = totals.get(match.team_a_id, 0)
        points_b = totals.get(match.team_b_id, 0)
        if points_a != points_b:
            winner = match.team_a if points_a > points_b else match.team_b
            note = f'Score tied. Earlier match points decided it: {points_a}-{points_b}.'
        else:
            if tiebreak_team is None or tiebreak_team.pk not in (match.team_a_id, match.team_b_id):
                raise ValueError(
                    'Scores are tied and earlier match points are equal. '
                    'Choose the tie-break winner.',
                )
            winner = tiebreak_team
            note = tiebreak_note.strip() or 'Score tied. The organizer resolved the tie.'

    with transaction.atomic():
        match.score_a = score_a
        match.score_b = score_b
        match.winner = winner
        match.status = Match.COMPLETED
        match.tiebreak_note = note
        if not match.lineup_a:
            match.lineup_a = lineup_snapshot(match.team_a)
        if not match.lineup_b:
            match.lineup_b = lineup_snapshot(match.team_b)
        match.save(
            update_fields=[
                'score_a',
                'score_b',
                'winner',
                'status',
                'tiebreak_note',
                'lineup_a',
                'lineup_b',
            ],
        )
        advance_winner(match, winner)
    return match
