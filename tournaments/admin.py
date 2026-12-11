from django.contrib import admin

from .models import Match, Registration, Tournament


class RegistrationInline(admin.TabularInline):
    model = Registration
    extra = 0


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = ('name', 'game', 'organizer', 'maximum_teams', 'status', 'champion')
    list_filter = ('status', 'game')
    search_fields = ('name', 'organizer__username')
    inlines = (RegistrationInline,)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('tournament', 'team', 'status', 'registered_at')
    list_filter = ('status',)


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        'tournament',
        'round_number',
        'match_number',
        'team_a',
        'team_b',
        'winner',
        'status',
    )
    list_filter = ('status', 'tournament')
