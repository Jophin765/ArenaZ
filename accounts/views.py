from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Count, Q
from django.shortcuts import redirect, render

from teams.models import Game, Team
from tournaments.models import Match, Registration, Tournament

from .decorators import captain_required, organizer_required
from .forms import SignupForm
from .models import is_organizer


def home(request):
    open_tournaments = list(
        Tournament.objects.filter(status=Tournament.REGISTRATION_OPEN)
        .select_related('game', 'organizer', 'champion')
        .order_by('-created_at')[:3]
    )
    if len(open_tournaments) < 3:
        extra = (
            Tournament.objects.exclude(status=Tournament.DRAFT)
            .exclude(pk__in=[item.pk for item in open_tournaments])
            .select_related('game', 'organizer', 'champion')
            .order_by('-created_at')[: 3 - len(open_tournaments)]
        )
        open_tournaments += list(extra)
    teams = Team.objects.select_related('game').prefetch_related('players').order_by('-created_at')[:6]
    preferred = {'valorant': 0, 'pubg': 1, 'call of duty': 2, 'league of legends': 3}
    games = list(
        Game.objects.annotate(
            team_total=Count('teams', distinct=True),
            tournament_total=Count('tournaments', distinct=True),
        )
    )
    games.sort(key=lambda game: (preferred.get(game.name.lower(), 99), game.name.lower()))
    completed = (
        Tournament.objects.filter(status=Tournament.COMPLETED, champion__isnull=False)
        .select_related('game', 'champion')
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
            'open_total': Tournament.objects.filter(status=Tournament.REGISTRATION_OPEN).count(),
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
        messages.success(request, 'Your account is ready.')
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


@organizer_required
def organizer_dashboard(request):
    if request.user.is_superuser:
        tournaments = Tournament.objects.select_related('game').all()
    else:
        tournaments = Tournament.objects.select_related('game').filter(organizer=request.user)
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
    return render(
        request,
        'accounts/organizer_dashboard.html',
        {
            'tournaments': tournaments,
            'summary': summary,
            'recent_matches': recent_matches,
        },
    )


@captain_required
def captain_dashboard(request):
    teams = (
        Team.objects.filter(captain=request.user)
        .select_related('game')
        .annotate(player_total=Count('players'))
    )
    roster_ready = sum(
        1 for team in teams if team.player_total == team.game.team_size
    )
    registrations = (
        Registration.objects.filter(team__captain=request.user)
        .select_related('team', 'tournament', 'tournament__game')
        .order_by('-registered_at')
    )
    upcoming_matches = (
        Match.objects.filter(status=Match.READY)
        .filter(Q(team_a__captain=request.user) | Q(team_b__captain=request.user))
        .select_related('tournament', 'team_a', 'team_b')
        .order_by('tournament__created_at', 'round_number', 'match_number')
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
        },
    )
