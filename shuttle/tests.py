from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from .models import Shuttle


class ShuttleApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="shuttle-user",
            email="shuttle@example.com",
            password="test-password",
        )
        self.client.force_authenticate(self.user)

    def test_shuttle_detail_returns_first_shuttle(self):
        Shuttle.objects.create(
            identifier="SHUTTLE-001",
            status="AVAILABLE",
            battery_percentage=85,
        )

        response = self.client.get(reverse("shuttle-detail"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["identifier"], "SHUTTLE-001")
        self.assertEqual(response.data["battery_percentage"], 85)

    def test_shuttle_detail_returns_message_when_no_shuttle_exists(self):
        response = self.client.get(reverse("shuttle-detail"))

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["message"], "No shuttle found.")

    def test_shuttle_requires_authentication(self):
        client = APIClient()

        response = client.get(reverse("shuttle-detail"))

        self.assertEqual(response.status_code, 401)
