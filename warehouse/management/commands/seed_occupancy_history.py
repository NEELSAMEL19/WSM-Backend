from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from warehouse.models import OccupancySnapshot, Pallet, WarehouseLocation


class Command(BaseCommand):
    help = "Create reproducible seven-day sample occupancy history"

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        total_storage = WarehouseLocation.objects.filter(
            location_type="STORAGE"
        ).count()
        if total_storage == 0:
            raise CommandError(
                "No storage locations found. Run initialize_warehouse first."
            )

        occupied = Pallet.objects.filter(
            location__location_type="STORAGE"
        ).count()

        created_count = 0
        sample_offsets = (-3, -2, -1, 1, 2, 1)
        for days_ago, offset in zip(range(6, 0, -1), sample_offsets):
            snapshot_date = today - timedelta(days=days_ago)
            sample_occupied = max(
                0,
                min(total_storage, occupied + offset),
            )
            _, created = OccupancySnapshot.objects.get_or_create(
                snapshot_date=snapshot_date,
                defaults={
                    "occupied_locations": sample_occupied,
                    "free_locations": total_storage - sample_occupied,
                    "total_storage_locations": total_storage,
                    "is_sample": True,
                },
            )
            created_count += int(created)

        OccupancySnapshot.objects.update_or_create(
            snapshot_date=today,
            defaults={
                "occupied_locations": occupied,
                "free_locations": total_storage - occupied,
                "total_storage_locations": total_storage,
                "is_sample": False,
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Occupancy history is ready. "
                f"{created_count} historical sample rows created."
            )
        )
