from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Count, Q
from django.shortcuts import redirect, render

from teams.models import Game, Player, Team, game_order_key
from tournaments.models import Match, Registration, Substitution, Tournament

from .decorators import captain_required, organizer_required
from .forms import ProfileForm, SignupForm
from .models import is_organizer
from .password_forms import PasswordChangeForm


def home(request):
    open_tournaments = list(
        Tournament.objects.public()
        .filter(status=Tournament.REGISTRATION_OPEN)
        .select_related('game', 'organizer', 'champion')
        .order_by('-created_at')[:3]
    )
    if len(open_tournaments) < 3:
        extra = (
            Tournament.objects.public()
            .exclude(status=Tournament.DRAFT)
            .exclude(pk__in=[item.pk for item in open_tournaments])
            .select_related('game', 'organizer', 'champion')
            .order_by('-created_at')[: 3 - len(open_tournaments)]
        )
        open_tournaments += list(extra)
    teams = Team.objects.select_related('game').prefetch_related('players').order_by('-created_at')[:6]
    games = list(
        Game.objects.annotate(
            team_total=Count('teams', distinct=True),
            tournament_total=Count(
                'tournaments',
                distinct=True,
                filter=Q(tournaments__is_demonstration=False),
            ),
        )
    )
    games.sort(key=lambda game: game_order_key(game.name))
    completed_query = Tournament.objects.public().filter(
        status=Tournament.COMPLETED,
        champion__isnull=False,
    )
    completed = (
        completed_query.select_related('game', 'champion')
        .prefetch_related('champion__players')
        .order_by('-created_at')[:3]
    )
    return render(
        request,
        'home.html',
        {
            'tournaments': open_tournaments,
            'teams': teams,
            'games': games,
            'completed_tournaments': completed,
            'champion_total': completed_query.count(),
            'open_total': Tournament.objects.public()
            .filter(status=Tournament.REGISTRATION_OPEN)
            .count(),
            'team_total': Team.objects.count(),
        },
    )


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Your account is ready. You are a captain.')
        return redirect('dashboard')
    return render(request, 'accounts/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('dashboard')
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    if is_organizer(request.user):
        return redirect('organizer_dashboard')
    return redirect('captain_dashboard')


@login_required
def account_settings(request):
    profile_form = ProfileForm(request.POST or None, user=request.user, prefix='profile')
    password_form = PasswordChangeForm(request.user, request.POST or None, prefix='password')
    if request.method == 'POST':
        if 'save_profile' in request.POST and profile_form.is_valid():
            display_name = profile_form.cleaned_data['display_name']
            first, _, last = display_name.partition(' ')
            request.user.first_name = first
            request.user.last_name = last
            request.user.save(update_fields=['first_name', 'last_name'])
            captain_entry = Player.objects.filter(
                linked_user=request.user,
                team__captain=request.user,
            ).first()
            if captain_entry is not None:
                captain_entry.in_game_name = display_name
                captain_entry.save(update_fields=['in_game_name'])
            messages.success(request, 'Display name saved.')
            return redirect('account_settings')
        if 'save_password' in request.POST and password_form.is_valid():
            password_form.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Password changed.')
            return redirect('account_settings')
    return render(
        request,
        'accounts/settings.html',
        {'profile_form': profile_form, 'password_form': password_form},
    )


@organizer_required
def organizer_dashboard(request):
    if request.user.is_superuser:
        tournaments = Tournament.objects.public().select_related('game').all()
    else:
        tournaments = (
            Tournament.objects.public()
            .select_related('game')
            .filter(organizer=request.user)
        )
    summary = {
        'total': tournaments.count(),
        'draft': tournaments.filter(status=Tournament.DRAFT).count(),
        'registration_open': tournaments.filter(status=Tournament.REGISTRATION_OPEN).count(),
        'registration_closed': tournaments.filter(
            status=Tournament.REGISTRATION_CLOSED,
        ).count(),
        'ongoing': tournaments.filter(status=Tournament.ONGOING).count(),
        'completed': tournaments.filter(status=Tournament.COMPLETED).count(),
        'pending': Registration.objects.filter(
            tournament__in=tournaments,
            status=Registration.PENDING,
        ).count(),
    }
    recent_matches = (
        Match.objects.filter(tournament__in=tournaments)
        .exclude(status=Match.PENDING)
        .select_related('tournament', 'team_a', 'team_b', 'winner')
        .order_by('-pk')[:6]
    )
    teams = (
        Team.objects.select_related('game', 'captain')
        .annotate(starting_total=Count('players', filter=Q(players__is_substitute=False)))
        .annotate(substitute_total=Count('players', filter=Q(players__is_substitute=True)))
        .order_by('game__name', 'name')
    )
    incomplete_teams = [team for team in teams if not team_roster_ready(team)]
    return render(
        request,
        'accounts/organizer_dashboard.html',
        {
            'tournaments': tournaments,
            'summary': summary,
            'recent_matches': recent_matches,
            'teams': teams,
            'incomplete_teams': incomplete_teams,
        },
    )


def team_roster_ready(team):
    return team.starting_total == team.game.team_size and team.substitute_total <= 1


@captain_required
def captain_dashboard(request):
    teams = list(
        Team.objects.filter(captain=request.user)
        .select_related('game')
        .annotate(starting_total=Count('players', filter=Q(players__is_substitute=False)))
        .annotate(substitute_total=Count('players', filter=Q(players__is_substitute=True)))
    )
    roster_ready = sum(1 for team in teams if team_roster_ready(team))
    registrations = (
        Registration.objects.filter(team__captain=request.user)
        .exclude(tournament__is_demonstration=True)
        .select_related('team', 'tournament', 'tournament__game')
        .order_by('-registered_at')
    )
    upcoming_matches = (
        Match.objects.filter(status__in=[Match.READY, Match.STARTED])
        .filter(Q(team_a__captain=request.user) | Q(team_b__captain=request.user))
        .exclude(tournament__is_demonstration=True)
        .select_related('tournament', 'team_a', 'team_b')
        .order_by('tournament__created_at', 'round_number', 'match_number')
    )
    substitutions = (
        Substitution.objects.filter(team__captain=request.user)
        .exclude(match__tournament__is_demonstration=True)
        .select_related('team', 'match', 'match__tournament', 'player_out', 'player_in')
        .order_by('-created_at')[:5]
    )
    return render(
        request,
        'accounts/captain_dashboard.html',
        {
            'teams': teams,
            'registrations': registrations,
            'upcoming_matches': upcoming_matches,
            'roster_ready': roster_ready,
            'pending_total': registrations.filter(status=Registration.PENDING).count(),
            'substitutions': substitutions,
        },
    )
