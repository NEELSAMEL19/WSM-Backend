from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from .models import WarehouseLocation, Pallet


class WarehouseApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="warehouse-user",
            email="warehouse@example.com",
            password="test-password",
        )
        self.client.force_authenticate(self.user)
        self.location = WarehouseLocation.objects.create(
            row_number=2,
            column_letter="A",
            location_type="STORAGE",
        )
        self.transfer = WarehouseLocation.objects.create(
            row_number=1,
            column_letter="A",
            location_type="TRANSFER",
        )

    def test_location_list_returns_counts(self):
        response = self.client.get(reverse("warehouse-locations"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_locations"], 2)
        self.assertEqual(response.data["total_storage"], 1)
        self.assertEqual(response.data["free_locations"], 1)

    def test_load_pallet_to_storage_location(self):
        response = self.client.post(
            reverse("load-pallet"),
            {
                "pallet_number": "PALLET-001",
                "barcode": "BARCODE-001",
                "product_name": "Test Product",
                "quantity": 10,
                "location": self.location.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Pallet.objects.filter(pallet_number="PALLET-001").exists())

    def test_load_rejects_transfer_location(self):
        response = self.client.post(
            reverse("load-pallet"),
            {
                "pallet_number": "PALLET-002",
                "barcode": "BARCODE-002",
                "product_name": "Test Product",
                "quantity": 10,
                "location": self.transfer.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unload_pallet_from_storage_location(self):
        Pallet.objects.create(
            pallet_number="PALLET-003",
            barcode="BARCODE-003",
            product_name="Test Product",
            quantity=5,
            location=self.location,
        )

        response = self.client.post(
            reverse("unload-pallet"),
            {"location": self.location.id},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "AVAILABLE")
        self.assertFalse(Pallet.objects.filter(location=self.location).exists())
