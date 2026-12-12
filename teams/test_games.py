from django.test import TestCase
from django.urls import reverse

from .models import Game


class GamePageTests(TestCase):
    def test_seeded_games_exist_once(self):
        names = (
            'Valorant',
            'PUBG',
            'Call of Duty',
            'League of Legends',
            'Apex Legends',
            'Counter-Strike 2',
            'Dota 2',
            'Rocket League',
            'Overwatch',
            'Street Fighter',
        )
        self.assertEqual(Game.objects.count(), len(names))
        for name in names:
            self.assertEqual(Game.objects.filter(name=name).count(), 1)

    def test_game_art_paths_are_set(self):
        expected = {
            'Valorant': 'images/games/valorant.jpg',
            'PUBG': 'images/games/pubg.jpg',
            'Call of Duty': 'images/games/call-of-duty.jpg',
            'League of Legends': 'images/games/league-of-legends.jpg',
            'Apex Legends': 'images/games/apex-legends.jpg',
            'Counter-Strike 2': 'images/games/counter-strike-2.jpg',
            'Dota 2': 'images/games/dota-2.jpg',
            'Rocket League': 'images/games/rocket-league.jpg',
            'Overwatch': 'images/games/overwatch.jpg',
            'Street Fighter': 'images/games/street-fighter.jpg',
        }
        for name, path in expected.items():
            self.assertEqual(Game.objects.get(name=name).art, path)

    def test_every_game_card_opens_its_detail_page(self):
        for game in Game.objects.all():
            response = self.client.get(reverse('game_detail', args=[game.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, game.name)

    def test_game_list_shows_artwork(self):
        response = self.client.get(reverse('game_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'images/games/valorant.jpg')
        self.assertContains(response, 'images/games/pubg.jpg')
        self.assertContains(response, 'images/games/street-fighter.jpg')
