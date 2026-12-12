from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import captain_required, organizer_required
from teams.models import Team

from .bracket import generate_bracket, lineup_snapshot, record_result
from .forms import MatchResultForm, RegistrationForm, TournamentForm
from .models import Match, Registration, Tournament
from .standings import compute_standings, earned_points


def public_tournament_or_404(request, pk):
    tournament = get_object_or_404(
        Tournament.objects.select_related('game', 'champion'),
        pk=pk,
    )
    if tournament.is_demonstration:
        raise Http404('No tournament found for this address.')
    return tournament


def tournament_list(request):
    tournaments = Tournament.objects.public().select_related('game', 'champion').all()
    return render(request, 'tournaments/tournament_list.html', {'tournaments': tournaments})


def champion_archive(request):
    champions = (
        Tournament.objects.public().filter(
            status=Tournament.COMPLETED,
            champion__isnull=False,
        )
        .select_related('game', 'champion')
        .prefetch_related('champion__players')
        .order_by('-created_at')
    )
    paginator = Paginator(champions, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(
        request,
        'tournaments/champion_archive.html',
        {'page_obj': page_obj, 'tournaments': page_obj, 'total': paginator.count},
    )


def tournament_detail(request, pk):
    tournament = public_tournament_or_404(request, pk)
    registrations = tournament.registrations.select_related('team').order_by('registered_at')
    approved = registrations.filter(status=Registration.APPROVED).select_related(
        'team',
        'team__captain',
    )
    results = (
        tournament.matches.filter(status=Match.COMPLETED)
        .select_related('team_a', 'team_b', 'winner')
        .order_by('-round_number', '-match_number')[:6]
    )
    own_team_registered = False
    can_register = False
    if request.user.is_authenticated:
        own_team_registered = registrations.filter(team__captain=request.user).exists()
        can_register = (
            tournament.status == Tournament.REGISTRATION_OPEN
            and not tournament.is_full
            and not own_team_registered
            and Team.objects.filter(
                captain=request.user,
                game=tournament.game,
                players__is_substitute=False,
            ).exists()
        )
    return render(
        request,
        'tournaments/tournament_detail.html',
        {
            'tournament': tournament,
            'registrations': registrations,
            'approved': approved,
            'is_owner': request.user.is_authenticated
            and (tournament.organizer_id == request.user.id or request.user.is_superuser),
            'can_register': can_register,
            'standings': compute_standings(tournament),
            'results': results,
        },
    )


def get_owned_tournament(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk)
    if tournament.is_demonstration:
        raise Http404('No tournament found for this address.')
    if tournament.organizer_id != request.user.id and not request.user.is_superuser:
        raise PermissionDenied
    if not tournament.can_delete:
        messages.error(request, 'This tournament cannot be deleted because the bracket has started.')
        return redirect('tournament_detail', pk=tournament.pk)
    return tournament


@organizer_required
def tournament_create(request):
    form = TournamentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        tournament = form.save(commit=False)
        tournament.organizer = request.user
        tournament.save()
        messages.success(request, 'Tournament created. Open registration when you are ready.')
        return redirect('tournament_detail', pk=tournament.pk)
    return render(
        request,
        'tournaments/tournament_form.html',
        {'form': form, 'title': 'Create tournament'},
    )


@organizer_required
def tournament_edit(request, pk):
    tournament = get_owned_tournament(request, pk)
    if tournament.has_bracket:
        messages.error(request, 'You cannot edit a tournament that has a bracket.')
        return redirect('tournament_detail', pk=tournament.pk)
    if not tournament.can_delete:
        messages.error(request, 'You cannot edit a tournament that has a bracket.')
        return redirect('tournament_detail', pk=tournament.pk)
    form = TournamentForm(request.POST or None, instance=tournament)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Tournament updated.')
        return redirect('tournament_detail', pk=tournament.pk)
    return render(
        request,
        'tournaments/tournament_form.html',
        {'form': form, 'title': 'Edit tournament'},
    )


@organizer_required
def tournament_delete(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk)
    if tournament.is_demonstration:
        raise Http404('No tournament found for this address.')
    if tournament.organizer_id != request.user.id and not request.user.is_superuser:
        raise PermissionDenied
    if not tournament.can_delete:
        messages.error(request, 'This tournament cannot be deleted because the bracket has started or the tournament is completed.')
        return redirect('tournament_detail', pk=tournament.pk)
    if request.method == 'POST':
        # Double-check can_delete in case bracket was generated after confirmation page was opened
        if not tournament.can_delete:
            messages.error(request, 'This tournament cannot be deleted. The bracket has started.')
            return redirect('tournament_detail', pk=tournament.pk)
        with transaction.atomic():
            tournament.delete()
        messages.success(request, 'Tournament deleted.')
        return redirect('tournament_list')
    return render(request, 'tournaments/confirm_delete_tournament.html', {'tournament': tournament})


@organizer_required
def open_registration(request, pk):
    tournament = get_owned_tournament(request, pk)
    if request.method == 'POST':
        if tournament.status in (Tournament.DRAFT, Tournament.REGISTRATION_CLOSED):
            tournament.status = Tournament.REGISTRATION_OPEN
            tournament.save(update_fields=['status'])
            messages.success(request, 'Registration is open.')
        else:
            messages.error(request, 'Registration can open only before the bracket starts.')
    return redirect('tournament_detail', pk=tournament.pk)


@organizer_required
def close_registration(request, pk):
    tournament = get_owned_tournament(request, pk)
    if request.method == 'POST':
        if tournament.status == Tournament.REGISTRATION_OPEN:
            tournament.status = Tournament.REGISTRATION_CLOSED
            tournament.save(update_fields=['status'])
            messages.success(request, 'Registration is closed. Existing teams stay in place.')
        else:
            messages.error(request, 'Registration is not open.')
    return redirect('tournament_detail', pk=tournament.pk)


@organizer_required
def registration_list(request, pk):
    tournament = get_owned_tournament(request, pk)
    registrations = (
        tournament.registrations.select_related('team', 'team__captain')
        .prefetch_related('team__players')
        .order_by('registered_at')
    )
    return render(
        request,
        'tournaments/registrations.html',
        {'tournament': tournament, 'registrations': registrations},
    )


def get_owned_registration(request, pk):
    registration = get_object_or_404(
        Registration.objects.select_related('tournament', 'team', 'team__game'),
        pk=pk,
    )
    if registration.tournament.organizer_id != request.user.id and not request.user.is_superuser:
        raise PermissionDenied
    return registration


@organizer_required
def approve_registration(request, pk):
    registration = get_owned_registration(request, pk)
    tournament = registration.tournament
    if request.method == 'POST':
        if tournament.status not in (Tournament.DRAFT, Tournament.REGISTRATION_OPEN):
            messages.error(request, 'You cannot change registrations after registration closes.')
        elif registration.status == Registration.APPROVED:
            messages.error(request, 'This registration is already approved.')
        elif not registration.team.is_eligible():
            messages.error(
                request,
                'This team does not meet the roster requirement of the game.',
            )
        elif tournament.is_full:
            messages.error(request, 'The tournament is full.')
        else:
            registration.status = Registration.APPROVED
            registration.save(update_fields=['status'])
            messages.success(request, 'Registration approved.')
    return redirect('registration_list', pk=tournament.pk)


@organizer_required
def reject_registration(request, pk):
    registration = get_owned_registration(request, pk)
    tournament = registration.tournament
    if request.method == 'POST':
        if tournament.status not in (Tournament.DRAFT, Tournament.REGISTRATION_OPEN):
            messages.error(request, 'You cannot change registrations after registration closes.')
        else:
            registration.status = Registration.REJECTED
            registration.save(update_fields=['status'])
            messages.success(request, 'Registration rejected.')
    return redirect('registration_list', pk=tournament.pk)


@captain_required
def register_team(request, pk):
    tournament = public_tournament_or_404(request, pk)
    if tournament.status != Tournament.REGISTRATION_OPEN:
        messages.error(request, 'Registration is not open for this tournament.')
        return redirect('tournament_detail', pk=tournament.pk)
    teams = Team.objects.filter(captain=request.user, game=tournament.game)
    form = RegistrationForm(request.POST or None, teams=teams)
    if request.method == 'POST' and form.is_valid():
        team = form.cleaned_data['team']
        if team.captain_id != request.user.id:
            messages.error(request, 'You can register only your own team.')
        elif team.game_id != tournament.game_id:
            messages.error(request, 'The team must play the same game as the tournament.')
        elif team.substitute_count > 1:
            messages.error(request, 'A team can have only one substitute.')
        elif not team.is_eligible():
            messages.error(
                request,
                f'This team needs exactly {tournament.game.team_size} starting players to register.',
            )
        elif tournament.is_full:
            messages.error(request, 'The tournament is full.')
        elif Registration.objects.filter(tournament=tournament, team=team).exists():
            messages.error(request, 'This team is already registered.')
        else:
            Registration.objects.create(tournament=tournament, team=team)
            messages.success(request, 'Registration sent. Wait for organizer approval.')
            return redirect('tournament_detail', pk=tournament.pk)
    return render(
        request,
        'tournaments/register.html',
        {'form': form, 'tournament': tournament},
    )


@organizer_required
def generate_tournament_bracket(request, pk):
    tournament = get_owned_tournament(request, pk)
    if request.method == 'POST':
        try:
            generate_bracket(tournament)
        except ValueError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, 'Bracket generated. The tournament is live.')
    return redirect('bracket', pk=tournament.pk)


def bracket(request, pk):
    tournament = public_tournament_or_404(request, pk)
    matches = tournament.matches.select_related('team_a', 'team_b', 'winner').order_by(
        'round_number',
        'match_number',
    )
    rounds = []
    for match in matches:
        if not rounds or rounds[-1]['number'] != match.round_number:
            rounds.append({'number': match.round_number, 'matches': []})
        rounds[-1]['matches'].append(match)
    total_rounds = len(rounds)
    for index, round_item in enumerate(rounds):
        remaining = 2 ** (total_rounds - index)
        if remaining == 2:
            round_item['label'] = 'Final'
        elif remaining == 4:
            round_item['label'] = 'Semifinal'
        elif remaining == 8:
            round_item['label'] = 'Quarterfinal'
        else:
            round_item['label'] = f'Round of {remaining}'
    is_owner = request.user.is_authenticated and (
        tournament.organizer_id == request.user.id or request.user.is_superuser
    )
    return render(
        request,
        'tournaments/bracket.html',
        {
            'tournament': tournament,
            'rounds': rounds,
            'is_owner': is_owner,
            'standings': compute_standings(tournament),
        },
    )


@organizer_required
def start_match(request, pk):
    match = get_object_or_404(
        Match.objects.select_related('tournament', 'team_a', 'team_b'),
        pk=pk,
    )
    if match.tournament.is_demonstration:
        raise Http404('No match found for this address.')
    if match.tournament.organizer_id != request.user.id and not request.user.is_superuser:
        raise PermissionDenied
    if request.method == 'POST':
        if match.status != Match.READY:
            messages.error(request, 'Only a ready match can start.')
        elif match.team_a is None or match.team_b is None:
            messages.error(request, 'Both teams must be known before the match starts.')
        else:
            match.status = Match.STARTED
            match.lineup_a = lineup_snapshot(match.team_a)
            match.lineup_b = lineup_snapshot(match.team_b)
            match.save(update_fields=['status', 'lineup_a', 'lineup_b'])
            messages.success(
                request,
                'Match started. The lineups are locked and substitutions are closed.',
            )
    return redirect('bracket', pk=match.tournament_id)


def standings(request, pk):
    tournament = public_tournament_or_404(request, pk)
    return render(
        request,
        'tournaments/standings.html',
        {'tournament': tournament, 'standings': compute_standings(tournament)},
    )


@organizer_required
def enter_result(request, pk):
    match = get_object_or_404(
        Match.objects.select_related('tournament', 'team_a', 'team_b'),
        pk=pk,
    )
    if match.tournament.is_demonstration:
        raise Http404('No match found for this address.')
    if match.tournament.organizer_id != request.user.id and not request.user.is_superuser:
        raise PermissionDenied
    if match.status in (Match.COMPLETED, Match.BYE):
        messages.error(request, 'This match cannot take a new result.')
        return redirect('bracket', pk=match.tournament_id)
    form = MatchResultForm(request.POST or None, match=match)
    if request.method == 'POST' and form.is_valid():
        try:
            record_result(
                match,
                form.cleaned_data['score_a'],
                form.cleaned_data['score_b'],
                form.tiebreak_team(),
                form.cleaned_data['tiebreak_note'],
            )
        except ValueError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, 'Result saved.')
            return redirect('bracket', pk=match.tournament_id)
    points = earned_points(match.tournament, exclude_match=match.pk)
    return render(
        request,
        'tournaments/match_result.html',
        {
            'form': form,
            'match': match,
            'tournament': match.tournament,
            'points_a': points.get(match.team_a_id, 0),
            'points_b': points.get(match.team_b_id, 0),
        },
    )
