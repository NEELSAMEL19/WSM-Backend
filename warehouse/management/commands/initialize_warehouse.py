
from django.core.management.base import BaseCommand
from django.db import transaction

from warehouse.models import WarehouseLocation


class Command(BaseCommand):
    help = "Initialize the 5x5 warehouse locations"

    @transaction.atomic
    def handle(self, *args, **options):

        created_count = 0

        for row in range(1, 6):
            for column in ["A", "B", "C", "D", "E"]:

                location_type = (
                    "TRANSFER"
                    if row == 1 and column == "A"
                    else "STORAGE"
                )

                location, created = (
                    WarehouseLocation.objects.get_or_create(
                        row_number=row,
                        column_letter=column,
                        defaults={
                            "location_type": location_type
                        }
                    )
                )

                if created:
                    created_count += 1
                elif location.location_type != location_type:
                    location.location_type = location_type
                    location.save(update_fields=["location_type"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Warehouse initialized successfully. "
                f"{created_count} new locations created."
            )
        )

        self.stdout.write(
            f"Total locations: {WarehouseLocation.objects.count()}"
        )
