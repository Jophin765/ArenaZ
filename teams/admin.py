from django.contrib import admin
from django.db.models import Count, Q

from .models import Game, Player, Team


class PlayerInline(admin.TabularInline):
    model = Player
    extra = 1
    fields = ('in_game_name', 'is_substitute', 'linked_user')


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('name', 'team_size', 'is_individual')
    search_fields = ('name',)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'game',
        'captain',
        'starting_total',
        'substitute_total',
        'roster_ready',
        'created_at',
    )
    list_filter = ('game',)
    search_fields = ('name', 'captain__username', 'captain__email')
    inlines = (PlayerInline,)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('game', 'captain').annotate(
            starting_total=Count('players', filter=Q(players__is_substitute=False)),
            substitute_total=Count('players', filter=Q(players__is_substitute=True)),
        )

    @admin.display(description='Starters', ordering='starting_total')
    def starting_total(self, team):
        return f'{team.starting_total} / {team.game.team_size}'

    @admin.display(description='Subs', ordering='substitute_total')
    def substitute_total(self, team):
        return team.substitute_total

    @admin.display(boolean=True, description='Roster ready')
    def roster_ready(self, team):
        return team.starting_total == team.game.team_size and team.substitute_total <= 1


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ('in_game_name', 'team', 'is_substitute', 'linked_user')
    list_filter = ('is_substitute', 'team__game')
    search_fields = ('in_game_name', 'team__name', 'linked_user__username')
