import os
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from shuttle.models import Shuttle
from .models import User
from warehouse.models import OccupancySnapshot, Pallet, WarehouseLocation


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


class AdminAccountManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='account-admin',
            password='Strong-admin-password-42',
            role='ADMIN',
        )
        self.user = User.objects.create_user(
            username='managed-user',
            password='Strong-user-password-42',
        )
        self.client = APIClient()

    def admin_client(self):
        self.client.force_authenticate(user=self.admin)
        return self.client

    def test_admin_can_list_users_and_filter_by_role_and_search(self):
        response = self.admin_client().get(
            '/api/users/?role=technician&search=managed'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [user['username'] for user in response.data],
            ['managed-user'],
        )

    def test_admin_can_create_auditor_and_password_is_hashed(self):
        response = self.admin_client().post(
            '/api/users/',
            {
                'username': 'new-auditor',
                'email': 'auditor@example.com',
                'password': 'Strong-auditor-password-42',
                'role': 'AUDITOR',
            },
        )

        self.assertEqual(response.status_code, 201)
        created_user = User.objects.get(username='new-auditor')
        self.assertEqual(created_user.role, 'AUDITOR')
        self.assertTrue(created_user.check_password('Strong-auditor-password-42'))
        self.assertNotIn('password', response.data)

    def test_admin_cannot_create_another_admin_through_registration(self):
        response = self.admin_client().post(
            '/api/users/',
            {
                'username': 'new-admin',
                'password': 'Strong-new-admin-password-42',
                'role': 'ADMIN',
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username='new-admin').exists())

    def test_registration_rejects_common_passwords(self):
        response = self.admin_client().post(
            '/api/users/',
            {
                'username': 'new-user',
                'password': 'password',
                'role': 'TECHNICIAN',
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username='new-user').exists())

    def test_admin_can_change_role_and_remove_access(self):
        response = self.admin_client().patch(
            f'/api/users/{self.user.pk}/',
            {
                'username': 'renamed-user',
                'email': 'updated@example.com',
                'role': 'AUDITOR',
                'is_active': False,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'renamed-user')
        self.assertEqual(self.user.email, 'updated@example.com')
        self.assertEqual(self.user.role, 'AUDITOR')
        self.assertFalse(self.user.is_active)

    def test_admin_cannot_deactivate_the_last_active_admin(self):
        response = self.admin_client().patch(
            f'/api/users/{self.admin.pk}/',
            {'is_active': False},
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_can_view_user_details(self):
        response = self.admin_client().get(f'/api/users/{self.user.pk}/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], 'managed-user')
        self.assertNotIn('password', response.data)

    def test_admin_can_reset_password(self):
        response = self.admin_client().post(
            f'/api/users/{self.user.pk}/reset-password/',
            {'password': 'New-strong-user-password-43'},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('New-strong-user-password-43'))
        self.assertNotIn('password', response.data)

    def test_admin_can_delete_user_access_without_deleting_account(self):
        response = self.admin_client().delete(f'/api/users/{self.user.pk}/')

        self.assertEqual(response.status_code, 204)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_non_admin_cannot_manage_accounts(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/api/users/')

        self.assertEqual(response.status_code, 403)


class DemoSeedCommandTests(TestCase):
    demo_environment = {
        'EVAL_ADMIN_USERNAME': 'seed-admin',
        'EVAL_ADMIN_PASSWORD': 'Local-admin-password-2026!',
        'EVAL_AUDITOR_USERNAME': 'seed-auditor',
        'EVAL_AUDITOR_PASSWORD': 'Local-auditor-password-2026!',
        'EVAL_TECHNICIAN_USERNAME': 'seed-technician',
        'EVAL_TECHNICIAN_PASSWORD': 'Local-technician-password-2026!',
    }

    def test_seed_demo_is_repeatable_and_preserves_non_demo_data(self):
        regular_user = User.objects.create_user(
            username='regular-account',
            password='Existing-user-password-2026!',
        )

        with patch.dict(os.environ, self.demo_environment):
            call_command('seed_demo', stdout=StringIO())
            call_command('seed_demo', stdout=StringIO())

        updated_environment = self.demo_environment.copy()
        updated_environment['EVAL_ADMIN_PASSWORD'] = (
            'Updated-local-admin-password-2026!'
        )
        with patch.dict(os.environ, updated_environment):
            call_command('seed_demo', stdout=StringIO())

        regular_user.refresh_from_db()
        self.assertFalse(regular_user.is_demo)
        self.assertTrue(
            regular_user.check_password('Existing-user-password-2026!')
        )
        self.assertEqual(User.objects.filter(is_demo=True).count(), 3)
        self.assertEqual(WarehouseLocation.objects.count(), 25)
        self.assertEqual(Pallet.objects.filter(
            pallet_number__startswith='DEMO-PALLET-'
        ).count(), 3)
        self.assertEqual(Shuttle.objects.filter(
            identifier='SHUTTLE-001'
        ).count(), 1)
        self.assertEqual(OccupancySnapshot.objects.count(), 7)
        self.assertTrue(
            User.objects.get(username='seed-admin').check_password(
                updated_environment['EVAL_ADMIN_PASSWORD']
            )
        )

    def test_seed_demo_refuses_to_overwrite_a_non_demo_account(self):
        existing_user = User.objects.create_user(
            username=self.demo_environment['EVAL_ADMIN_USERNAME'],
            password='Existing-user-password-2026!',
        )

        with patch.dict(os.environ, self.demo_environment):
            with self.assertRaises(CommandError):
                call_command('seed_demo', stdout=StringIO())

        existing_user.refresh_from_db()
        self.assertTrue(
            existing_user.check_password('Existing-user-password-2026!')
        )
        self.assertEqual(WarehouseLocation.objects.count(), 0)
