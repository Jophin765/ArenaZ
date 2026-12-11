from django.test import TestCase
from django.urls import reverse

from .models import Game


class GamePageTests(TestCase):
    def test_seeded_games_exist_once(self):
        for name in ('Valorant', 'PUBG', 'Call of Duty', 'League of Legends'):
            self.assertEqual(Game.objects.filter(name=name).count(), 1)

    def test_game_art_paths_are_set(self):
        expected = {
            'Valorant': 'images/games/valorant.jpg',
            'PUBG': 'images/games/pubg.png',
            'Call of Duty': 'images/games/call-of-duty.png',
            'League of Legends': 'images/games/league-of-legends.png',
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
        self.assertContains(response, 'images/games/pubg.png')
