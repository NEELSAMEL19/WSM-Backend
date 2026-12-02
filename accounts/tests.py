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


class AdminRegistrationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='registration-admin',
            password='Strong-admin-password-2026!',
            role='ADMIN',
        )
        self.client = APIClient()

    def test_registration_requires_authentication(self):
        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'anonymous-user',
                'password': 'Strong-anonymous-password-2026!',
            },
        )

        self.assertEqual(response.status_code, 401)
        self.assertFalse(User.objects.filter(username='anonymous-user').exists())

    def test_admin_can_create_a_technician(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'new-technician',
                'email': 'technician@example.com',
                'password': 'Strong-technician-password-2026!',
                'role': 'TECHNICIAN',
            },
        )

        self.assertEqual(response.status_code, 201)
        created_user = User.objects.get(username='new-technician')
        self.assertEqual(created_user.role, 'TECHNICIAN')
        self.assertTrue(
            created_user.check_password('Strong-technician-password-2026!')
        )
        self.assertNotIn('password', response.data)

    def test_registration_is_not_available_to_non_admins(self):
        technician = User.objects.create_user(
            username='regular-technician',
            password='Strong-technician-password-2026!',
        )
        self.client.force_authenticate(user=technician)

        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'another-technician',
                'password': 'Strong-another-password-2026!',
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            User.objects.filter(username='another-technician').exists()
        )

    def test_admin_cannot_create_another_admin_through_registration(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'new-admin',
                'password': 'Strong-new-admin-password-2026!',
                'role': 'ADMIN',
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username='new-admin').exists())


class RemovedAccountManagementRouteTests(TestCase):
    def test_account_creation_and_management_routes_are_not_registered(self):
        client = APIClient()
        routes = (
            ('get', '/api/auth/admin/users/'),
            ('get', '/api/users/'),
        )

        for method, path in routes:
            with self.subTest(method=method, path=path):
                response = getattr(client, method)(path)
                self.assertEqual(response.status_code, 404)
