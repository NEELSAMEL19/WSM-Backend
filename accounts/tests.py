from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import User


@override_settings(AUTH_COOKIE_SECURE=True)
class AuthCookieTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='test-user',
            password='test-password',
        )
        self.client = APIClient()

    def login(self):
        return self.client.post(
            '/api/auth/login/',
            {'username': 'test-user', 'password': 'test-password'},
        )

    def test_login_sets_http_only_cookies_without_returning_tokens(self):
        response = self.login()

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('access', response.data)
        self.assertNotIn('refresh', response.data)
        for cookie_name in ('access_token', 'refresh_token'):
            cookie = response.cookies[cookie_name]
            self.assertTrue(cookie['httponly'])
            self.assertTrue(cookie['secure'])
            self.assertEqual(cookie['samesite'], 'Lax')

    def test_access_cookie_authenticates_current_user(self):
        self.login()

        response = self.client.get('/api/auth/me/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], self.user.username)

    def test_refresh_uses_cookie_and_does_not_return_token(self):
        self.login()

        response = self.client.post('/api/auth/token/refresh/')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('access', response.data)
        self.assertIn('access_token', response.cookies)

    def test_refresh_rejects_missing_cookie(self):
        response = self.client.post('/api/auth/token/refresh/')

        self.assertEqual(response.status_code, 401)

    def test_logout_clears_auth_cookies(self):
        self.login()

        response = self.client.post('/api/auth/logout/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies['access_token']['max-age'], 0)
        self.assertEqual(response.cookies['refresh_token']['max-age'], 0)

    def test_refresh_requires_csrf_for_cookie_clients(self):
        client = APIClient(enforce_csrf_checks=True)
        csrf_response = client.get('/api/auth/csrf/')
        csrf_token = csrf_response.data['csrfToken']
        login_response = client.post(
            '/api/auth/login/',
            {'username': 'test-user', 'password': 'test-password'},
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(login_response.status_code, 200)

        response = client.post('/api/auth/token/refresh/')

        self.assertEqual(response.status_code, 403)
