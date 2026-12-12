from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class SimplePasswordTests(TestCase):
    def test_short_simple_password_is_accepted_and_hashed(self):
        response = self.client.post(
            reverse('signup'),
            {
                'display_name': 'Player One',
                'username': 'playerone',
                'email': 'playerone@example.com',
                'password1': 'abc',
                'password2': 'abc',
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='playerone')
        self.assertTrue(user.check_password('abc'))
        self.assertFalse(user.password == 'abc')
        self.assertTrue(user.password.startswith('pbkdf2_'))

    def test_password_similar_to_username_is_accepted(self):
        response = self.client.post(
            reverse('signup'),
            {
                'display_name': 'Captain Z',
                'username': 'captainz',
                'email': 'captainz@example.com',
                'password1': 'captainz',
                'password2': 'captainz',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.get(username='captainz').check_password('captainz'))

    def test_login_accepts_the_simple_password(self):
        User.objects.create_user(username='simple', password='123')
        response = self.client.post(
            reverse('login'),
            {'username': 'simple', 'password': '123'},
        )
        self.assertEqual(response.status_code, 302)

    def test_empty_password_is_rejected(self):
        response = self.client.post(
            reverse('signup'),
            {
                'display_name': 'Empty User',
                'username': 'emptyuser',
                'email': 'empty@example.com',
                'password1': '',
                'password2': '',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='emptyuser').exists())
