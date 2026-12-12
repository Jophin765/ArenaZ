from django.contrib import admin

from .models import Match, Registration, Substitution, Tournament


class RegistrationInline(admin.TabularInline):
    model = Registration
    extra = 0


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'game',
        'organizer',
        'membership',
        'maximum_teams',
        'status',
        'is_demonstration',
        'champion',
    )
    list_filter = ('status', 'game', 'membership', 'is_demonstration')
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
    search_fields = ('tournament__name', 'team_a__name', 'team_b__name')


@admin.register(Substitution)
class SubstitutionAdmin(admin.ModelAdmin):
    list_display = ('team', 'match', 'player_out', 'player_in', 'requested_by', 'created_at')
    list_filter = ('team__game',)
    search_fields = ('team__name', 'player_out__in_game_name', 'player_in__in_game_name')
