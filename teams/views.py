from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import captain_required
from tournaments.forms import SubstitutionForm
from tournaments.models import Match, Registration, Substitution

from .forms import PlayerForm, TeamForm
from .models import Game, Player, Team, game_order_key


def game_list(request):
    games = Game.objects.annotate(
        team_total=Count('teams', distinct=True),
        tournament_total=Count(
            'tournaments',
            distinct=True,
            filter=Q(tournaments__is_demonstration=False),
        ),
    )
    games = sorted(games, key=lambda game: game_order_key(game.name))
    return render(request, 'teams/game_list.html', {'games': games})


def game_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    teams = game.teams.select_related('captain').all()
    tournaments = (
        game.tournaments.public().select_related('organizer', 'champion').all()
    )
    return render(
        request,
        'teams/game_detail.html',
        {'game': game, 'teams': teams, 'tournaments': tournaments},
    )


def team_list(request):
    teams = Team.objects.select_related('game', 'captain').prefetch_related('players').all()
    return render(request, 'teams/team_list.html', {'teams': teams})


def open_matches_for(team):
    return (
        Match.objects.filter(status=Match.READY)
        .filter(Q(team_a=team) | Q(team_b=team))
        .exclude(tournament__is_demonstration=True)
        .select_related('tournament', 'tournament__game', 'team_a', 'team_b')
        .order_by('tournament__created_at', 'round_number', 'match_number')
    )


def team_detail(request, pk):
    team = get_object_or_404(Team.objects.select_related('game', 'captain'), pk=pk)
    starting = team.starting_players.select_related('linked_user')
    substitutes = team.substitute_players.select_related('linked_user')
    registrations = (
        team.registrations.exclude(tournament__is_demonstration=True)
        .select_related('tournament')
        .order_by('-registered_at')
    )
    is_owner = request.user.is_authenticated and team.captain_id == request.user.id
    substitution_rows = []
    can_substitute = False
    if is_owner:
        used_match_ids = set(
            team.substitutions.values_list('match_id', flat=True),
        )
        for match in open_matches_for(team):
            if match.pk in used_match_ids:
                continue
            substitution_rows.append(
                {'match': match, 'form': SubstitutionForm(team=team)},
            )
        can_substitute = bool(substitution_rows) and team.substitute_count == 1
    return render(
        request,
        'teams/team_detail.html',
        {
            'team': team,
            'players': team.players.select_related('linked_user'),
            'starting': starting,
            'substitutes': substitutes,
            'captain_player': team.captain_player,
            'registrations': registrations,
            'is_owner': is_owner,
            'substitution_rows': substitution_rows,
            'can_substitute': can_substitute,
            'substitutions': team.substitutions.exclude(
                match__tournament__is_demonstration=True,
            ).select_related('match', 'player_out', 'player_in'),
        },
    )


def get_owned_team(request, pk):
    team = get_object_or_404(Team, pk=pk)
    if team.captain_id != request.user.id:
        raise PermissionDenied
    return team


@captain_required
def team_create(request):
    form = TeamForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        team = form.save(commit=False)
        team.captain = request.user
        team.save()
        team.add_captain_player()
        messages.success(request, 'Team created. You are the captain and you hold one starting slot.')
        return redirect('team_detail', pk=team.pk)
    return render(request, 'teams/team_form.html', {'form': form, 'title': 'Create team'})


@captain_required
def team_edit(request, pk):
    team = get_owned_team(request, pk)
    form = TeamForm(request.POST or None, instance=team)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Team updated.')
        return redirect('team_detail', pk=team.pk)
    return render(request, 'teams/team_form.html', {'form': form, 'title': 'Edit team'})


@captain_required
def team_delete(request, pk):
    team = get_owned_team(request, pk)
    active = team.registrations.filter(
        status__in=[Registration.PENDING, Registration.APPROVED],
    ).select_related('tournament')
    if request.method == 'POST':
        if active.exists():
            messages.error(request, 'This team is taking part in a tournament and cannot be deleted.')
            return redirect('team_detail', pk=team.pk)
        team.delete()
        messages.success(request, 'Team deleted.')
        return redirect('team_list')
    return render(
        request,
        'teams/confirm_delete.html',
        {'title': 'Delete team', 'object_name': team.name, 'blocked': active.exists()},
    )


def get_owned_player(request, pk):
    player = get_object_or_404(Player.objects.select_related('team', 'team__game'), pk=pk)
    if player.team.captain_id != request.user.id:
        raise PermissionDenied
    return player


@captain_required
def player_add(request, pk):
    team = get_owned_team(request, pk)
    if request.method == 'POST':
        wants_substitute = request.POST.get('is_substitute') == 'on'
    else:
        wants_substitute = request.GET.get('role') == 'substitute'
    if wants_substitute and team.substitute_count >= 1:
        messages.error(request, 'This team already has a substitute.')
        return redirect('team_detail', pk=team.pk)
    if not wants_substitute and team.starting_count >= team.game.team_size:
        messages.error(
            request,
            f'This team already has {team.game.team_size} starting players.',
        )
        return redirect('team_detail', pk=team.pk)
    initial = {'is_substitute': wants_substitute}
    form = PlayerForm(request.POST or None, team=team, initial=initial)
    if request.method == 'POST' and form.is_valid():
        player = form.save(commit=False)
        player.team = team
        player.linked_user = None
        player.save()
        messages.success(request, 'Player added.')
        return redirect('team_detail', pk=team.pk)
    return render(
        request,
        'teams/player_form.html',
        {'form': form, 'title': 'Add player', 'team': team},
    )


@captain_required
def player_edit(request, pk):
    player = get_owned_player(request, pk)
    form = PlayerForm(request.POST or None, instance=player, team=player.team)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Player updated.')
        return redirect('team_detail', pk=player.team_id)
    return render(
        request,
        'teams/player_form.html',
        {'form': form, 'title': 'Edit player', 'team': player.team},
    )


@captain_required
def player_delete(request, pk):
    player = get_owned_player(request, pk)
    team = player.team
    if player.linked_user_id == team.captain_id:
        messages.error(request, 'The captain holds one starting slot and cannot be removed.')
        return redirect('team_detail', pk=team.pk)
    if request.method == 'POST':
        player.delete()
        messages.success(request, 'Player removed.')
        return redirect('team_detail', pk=team.pk)
    return render(
        request,
        'teams/confirm_delete.html',
        {'title': 'Remove player', 'object_name': player.in_game_name, 'blocked': False},
    )


def substitution_block_reason(team, match):
    if not match.involves(team):
        return 'This match does not include your team.'
    if match.status != Match.READY:
        return 'A substitution is possible only before the match starts.'
    if match.has_lineup_snapshot():
        return 'This match already has a locked lineup.'
    if team.substitute_count != 1:
        return 'Add one substitute before you request a substitution.'
    if Substitution.objects.filter(team=team, match=match).exists():
        return 'You already used the substitute in this match.'
    return ''


@captain_required
def substitution_request(request, pk, match_pk):
    team = get_owned_team(request, pk)
    match = get_object_or_404(
        Match.objects.select_related('tournament', 'team_a', 'team_b'),
        pk=match_pk,
    )
    reason = substitution_block_reason(team, match)
    if reason:
        messages.error(request, reason)
        return redirect('team_detail', pk=team.pk)
    form = SubstitutionForm(request.POST or None, team=team)
    if request.method == 'POST' and form.is_valid():
        player_in = form.cleaned_data['player_in']
        player_out = form.cleaned_data['player_out']
        with transaction.atomic():
            if Match.objects.select_for_update().get(pk=match.pk).status != Match.READY:
                messages.error(request, 'The match started. Substitutions are closed.')
                return redirect('team_detail', pk=team.pk)
            player_in.is_substitute = False
            player_in.save(update_fields=['is_substitute'])
            player_out.is_substitute = True
            player_out.save(update_fields=['is_substitute'])
            Substitution.objects.create(
                team=team,
                match=match,
                player_out=player_out,
                player_in=player_in,
                requested_by=request.user,
            )
        messages.success(
            request,
            f'{player_in.in_game_name} now starts and {player_out.in_game_name} is the substitute.',
        )
        return redirect('team_detail', pk=team.pk)
    for errors in form.errors.values():
        for error in errors:
            messages.error(request, error)
    return redirect('team_detail', pk=team.pk)
