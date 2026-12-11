from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import captain_required
from tournaments.models import Registration

from .forms import PlayerForm, TeamForm
from .models import Game, Player, Team


def game_list(request):
    games = Game.objects.annotate(
        team_total=Count('teams', distinct=True),
        tournament_total=Count('tournaments', distinct=True),
    )
    return render(request, 'teams/game_list.html', {'games': games})


def game_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    teams = game.teams.select_related('captain').all()
    tournaments = game.tournaments.select_related('organizer', 'champion').all()
    return render(
        request,
        'teams/game_detail.html',
        {'game': game, 'teams': teams, 'tournaments': tournaments},
    )


def team_list(request):
    teams = Team.objects.select_related('game', 'captain').prefetch_related('players').all()
    return render(request, 'teams/team_list.html', {'teams': teams})


def team_detail(request, pk):
    team = get_object_or_404(Team.objects.select_related('game', 'captain'), pk=pk)
    players = team.players.all()
    registrations = team.registrations.select_related('tournament').order_by('-registered_at')
    return render(
        request,
        'teams/team_detail.html',
        {
            'team': team,
            'players': players,
            'registrations': registrations,
            'is_owner': request.user.is_authenticated and team.captain_id == request.user.id,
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
        messages.success(request, 'Team created.')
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
    if team.is_full():
        messages.error(request, f'This team already has {team.game.team_size} players.')
        return redirect('team_detail', pk=team.pk)
    form = PlayerForm(request.POST or None, team=team)
    if request.method == 'POST' and form.is_valid():
        player = form.save(commit=False)
        player.team = team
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
    if request.method == 'POST':
        player.delete()
        messages.success(request, 'Player removed.')
        return redirect('team_detail', pk=team.pk)
    return render(
        request,
        'teams/confirm_delete.html',
        {'title': 'Remove player', 'object_name': player.in_game_name, 'blocked': False},
    )
