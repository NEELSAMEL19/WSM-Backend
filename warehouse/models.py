from django.db import models
from django.core.validators import MinValueValidator


class WarehouseLocation(models.Model):

    LOCATION_TYPE_CHOICES = [
        ("TRANSFER", "Transfer Point"),
        ("STORAGE", "Storage"),
    ]

    COLUMN_CHOICES = [
        ("A", "A"),
        ("B", "B"),
        ("C", "C"),
        ("D", "D"),
        ("E", "E"),
    ]

    row_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )

    column_letter = models.CharField(
        max_length=1,
        choices=COLUMN_CHOICES
    )

    location_type = models.CharField(
        max_length=10,
        choices=LOCATION_TYPE_CHOICES,
        default="STORAGE"
    )

    class Meta:
        ordering = ["row_number", "column_letter"]
        constraints = [
            models.UniqueConstraint(
                fields=["row_number", "column_letter"],
                name="unique_warehouse_location"
            ),
            models.CheckConstraint(
                condition=models.Q(row_number__gte=1) &
                          models.Q(row_number__lte=5),
                name="valid_warehouse_row"
            ),
        ]

    @property
    def location_code(self):
        return f"{self.column_letter}{self.row_number}"

    @property
    def is_occupied(self):
        return hasattr(self, "pallet")

    def clean(self):
        from django.core.exceptions import ValidationError

        is_transfer = (
            self.row_number == 1 and
            self.column_letter == "A"
        )

        expected_type = "TRANSFER" if is_transfer else "STORAGE"

        if self.location_type != expected_type:
            raise ValidationError({
                "location_type": (
                    f"{self.location_code} must be {expected_type}."
                )
            })

    def __str__(self):
        return self.location_code


class Pallet(models.Model):

    pallet_number = models.CharField(
        max_length=100,
        unique=True
    )

    barcode = models.CharField(
        max_length=150,
        unique=True
    )

    product_name = models.CharField(
        max_length=255
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    location = models.OneToOneField(
        WarehouseLocation,
        on_delete=models.PROTECT,
        related_name="pallet"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.location_id and self.location.location_type != "STORAGE":
            raise ValidationError({
                "location": "Pallets cannot be stored at transfer point A1."
            })

        if self.quantity is not None and self.quantity < 1:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

    def __str__(self):
        return self.pallet_number


class OccupancySnapshot(models.Model):

    snapshot_date = models.DateField(unique=True)
    occupied_locations = models.PositiveSmallIntegerField()
    free_locations = models.PositiveSmallIntegerField()
    total_storage_locations = models.PositiveSmallIntegerField()
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["snapshot_date"]

    def __str__(self):
        return f"Occupancy on {self.snapshot_date}"
