from django.test import TestCase
from django.urls import reverse
from django.core.management import call_command
from rest_framework.test import APIClient

from accounts.models import User
from .models import (
    OccupancySnapshot,
    Pallet,
    WarehouseActivityLog,
    WarehouseLocation,
)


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
        activity = WarehouseActivityLog.objects.get()
        self.assertEqual(activity.action, "LOAD")
        self.assertEqual(activity.actor, self.user)

    def test_pallet_list_includes_location(self):
        Pallet.objects.create(
            pallet_number="PALLET-010",
            barcode="BARCODE-010",
            product_name="Test Product",
            quantity=5,
            location=self.location,
        )

        response = self.client.get(reverse("pallet-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["location_code"], "A2")

    def test_pallet_detail_returns_one_pallet(self):
        pallet = Pallet.objects.create(
            pallet_number="PALLET-011",
            barcode="BARCODE-011",
            product_name="Test Product",
            quantity=5,
            location=self.location,
        )

        response = self.client.get(
            reverse("pallet-detail", args=[pallet.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["pallet_number"], "PALLET-011")
        self.assertEqual(response.data["location_code"], "A2")

    def test_pallet_search_matches_barcode_and_product_name(self):
        Pallet.objects.create(
            pallet_number="PALLET-012",
            barcode="ABC123",
            product_name="Test Product",
            quantity=5,
            location=self.location,
        )

        for query in ("ABC123", "test product"):
            with self.subTest(query=query):
                response = self.client.get(
                    reverse("pallet-search"),
                    {"q": query},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.data), 1)
                self.assertEqual(
                    response.data[0]["pallet_number"],
                    "PALLET-012",
                )

    def test_pallet_search_requires_non_empty_query(self):
        response = self.client.get(reverse("pallet-search"))

        self.assertEqual(response.status_code, 400)

    def test_pallet_barcode_lookup_returns_matching_pallet(self):
        Pallet.objects.create(
            pallet_number="PALLET-BARCODE",
            barcode="SCAN-123",
            product_name="Scanned Product",
            quantity=4,
            location=self.location,
        )

        response = self.client.get(
            reverse("pallet-barcode-lookup"),
            {"barcode": "SCAN-123"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["pallet_number"], "PALLET-BARCODE")
        self.assertEqual(response.data["location_code"], "A2")

    def test_pallet_barcode_lookup_validates_and_rejects_unknown_codes(self):
        missing_code = self.client.get(reverse("pallet-barcode-lookup"))
        unknown_code = self.client.get(
            reverse("pallet-barcode-lookup"),
            {"barcode": "UNKNOWN"},
        )

        self.assertEqual(missing_code.status_code, 400)
        self.assertEqual(unknown_code.status_code, 404)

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
        activity = WarehouseActivityLog.objects.get()
        self.assertEqual(activity.action, "UNLOAD")
        self.assertEqual(activity.pallet_number, "PALLET-003")
        self.assertEqual(activity.barcode, "BARCODE-003")

    def test_auditor_cannot_load_or_unload_pallets(self):
        auditor = User.objects.create_user(
            username="warehouse-auditor",
            password="test-password",
            role="AUDITOR",
        )
        self.client.force_authenticate(auditor)

        load_response = self.client.post(
            reverse("load-pallet"),
            {
                "pallet_number": "PALLET-020",
                "barcode": "BARCODE-020",
                "product_name": "Test Product",
                "quantity": 3,
                "location": self.location.id,
            },
            format="json",
        )
        self.assertEqual(load_response.status_code, 403)
        self.assertFalse(Pallet.objects.filter(pallet_number="PALLET-020").exists())

        pallet = Pallet.objects.create(
            pallet_number="PALLET-021",
            barcode="BARCODE-021",
            product_name="Test Product",
            quantity=3,
            location=self.location,
        )
        unload_response = self.client.post(
            reverse("unload-pallet"),
            {"location": self.location.id},
            format="json",
        )

        self.assertEqual(unload_response.status_code, 403)
        self.assertTrue(Pallet.objects.filter(pk=pallet.pk).exists())

    def test_admin_can_load_and_unload_pallets(self):
        admin_user = User.objects.create_user(
            username="warehouse-admin",
            password="test-password",
            role="ADMIN",
        )
        self.client.force_authenticate(admin_user)

        load_response = self.client.post(
            reverse("load-pallet"),
            {
                "pallet_number": "PALLET-022",
                "barcode": "BARCODE-022",
                "product_name": "Test Product",
                "quantity": 3,
                "location": self.location.id,
            },
            format="json",
        )
        self.assertEqual(load_response.status_code, 201)

        unload_response = self.client.post(
            reverse("unload-pallet"),
            {"location": self.location.id},
            format="json",
        )
        self.assertEqual(unload_response.status_code, 200)

    def test_dashboard_returns_live_summary_pallets_and_seven_day_history(self):
        Pallet.objects.create(
            pallet_number="PALLET-DASH",
            barcode="BARCODE-DASH",
            product_name="Dashboard Product",
            quantity=7,
            location=self.location,
        )
        call_command("seed_occupancy_history", verbosity=0)

        auditor = User.objects.create_user(
            username="dashboard-auditor",
            password="test-password",
            role="AUDITOR",
        )
        self.client.force_authenticate(auditor)
        response = self.client.get(reverse("warehouse-dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["warehouse"]["occupied_locations"], 1)
        self.assertEqual(response.data["warehouse"]["free_locations"], 0)
        self.assertEqual(response.data["pallets"][0]["pallet_number"], "PALLET-DASH")
        self.assertEqual(len(response.data["occupancy_history"]), 7)
        self.assertEqual(response.data["occupancy_history"][-1]["source"], "live")

    def test_dashboard_shows_technicians_operations_without_history(self):
        response = self.client.get(reverse("warehouse-dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["occupancy_history"], [])

        admin_user = User.objects.create_user(
            username="dashboard-admin",
            password="test-password",
            role="ADMIN",
        )
        self.client.force_authenticate(admin_user)
        response = self.client.get(reverse("warehouse-dashboard"))

        self.assertEqual(response.status_code, 200)

    def test_occupancy_seed_is_idempotent(self):
        call_command("seed_occupancy_history", verbosity=0)
        call_command("seed_occupancy_history", verbosity=0)

        self.assertEqual(OccupancySnapshot.objects.count(), 7)

    def test_auditor_can_access_logs_and_inventory_activity_reports(self):
        self.client.post(
            reverse("load-pallet"),
            {
                "pallet_number": "PALLET-REPORT",
                "barcode": "BARCODE-REPORT",
                "product_name": "Report Product",
                "quantity": 8,
                "location": self.location.id,
            },
            format="json",
        )
        auditor = User.objects.create_user(
            username="report-auditor",
            password="test-password",
            role="AUDITOR",
        )
        self.client.force_authenticate(auditor)
        inventory_response = self.client.get(
            reverse("warehouse-inventory-report")
        )
        self.client.force_authenticate(self.user)
        self.client.post(
            reverse("unload-pallet"),
            {"location": self.location.id},
            format="json",
        )

        self.client.force_authenticate(auditor)
        logs_response = self.client.get(reverse("warehouse-audit-logs"))
        activity_response = self.client.get(
            reverse("warehouse-activity-report")
        )

        self.assertEqual(inventory_response.status_code, 200)
        self.assertEqual(
            inventory_response.data["summary"]["total_quantity"],
            8,
        )
        self.assertEqual(
            inventory_response.data["products"][0]["product_name"],
            "Report Product",
        )
        self.assertEqual(logs_response.status_code, 200)
        self.assertEqual(len(logs_response.data), 2)
        self.assertEqual(logs_response.data[0]["action"], "UNLOAD")
        self.assertEqual(logs_response.data[0]["pallet_number"], "PALLET-REPORT")
        self.assertEqual(activity_response.status_code, 200)
        self.assertEqual(activity_response.data["summary"]["loads"], 1)
        self.assertEqual(activity_response.data["summary"]["unloads"], 1)
        self.assertEqual(len(activity_response.data["activity_by_day"]), 1)

    def test_technician_cannot_access_audit_logs_or_reports(self):
        for endpoint in (
            "warehouse-audit-logs",
            "warehouse-inventory-report",
            "warehouse-activity-report",
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(reverse(endpoint))
                self.assertEqual(response.status_code, 403)
