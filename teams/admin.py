from django.contrib import admin

from .models import Game, Player, Team


class PlayerInline(admin.TabularInline):
    model = Player
    extra = 1


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('name', 'team_size')
    search_fields = ('name',)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'game', 'captain', 'created_at')
    list_filter = ('game',)
    search_fields = ('name', 'captain__username')
    inlines = (PlayerInline,)


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ('in_game_name', 'team')
    search_fields = ('in_game_name', 'team__name')
