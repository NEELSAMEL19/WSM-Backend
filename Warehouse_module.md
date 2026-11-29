Step 1
python manage.py startapp warehouse 

Step 2 
Open config/settings.py and add:
INSTALLED_APPS = [
    # Existing Django apps
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'accounts',

    # New application
    'warehouse',
]

Step-3 
Open warehouse/models.py and replace its contents with:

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


Step - 4 Create these folders
warehouse/
├── management/
│   ├── __init__.py
│   └── commands/
│       ├── __init__.py
│       └── initialize_warehouse.py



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


Step - 4
create database migrations
python manage.py makemigrations warehouse
python manage.py migrate

This creates the warehouse location and pallet tables in your database.

Step - 5
Verify your models
python manage.py shell
from warehouse.models import WarehouseLocation

print(WarehouseLocation.objects.count())

print(
    WarehouseLocation.objects.filter(
        location_type="TRANSFER"
    ).count()
)

print(
    WarehouseLocation.objects.filter(
        location_type="STORAGE"
    ).count()
)

Step - 6
Create warehouse/serializers.py

from rest_framework import serializers

from .models import WarehouseLocation, Pallet


class PalletSerializer(serializers.ModelSerializer):

    class Meta:
        model = Pallet
        fields = [
            "id",
            "pallet_number",
            "barcode",
            "product_name",
            "quantity",
            "created_at",
            "updated_at",
        ]


class WarehouseLocationSerializer(serializers.ModelSerializer):

    location_code = serializers.ReadOnlyField()
    is_occupied = serializers.ReadOnlyField()

    pallet = PalletSerializer(read_only=True)

    class Meta:
        model = WarehouseLocation
        fields = [
            "id",
            "location_code",
            "row_number",
            "column_letter",
            "location_type",
            "is_occupied",
            "pallet",
        ]


Create warehouse/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import WarehouseLocation, Pallet
from .serializers import WarehouseLocationSerializer


class WarehouseLocationListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        locations = WarehouseLocation.objects.select_related(
            "pallet"
        ).all()

        serializer = WarehouseLocationSerializer(
            locations,
            many=True
        )

        storage_locations = locations.filter(
            location_type="STORAGE"
        )

        occupied_count = sum(
            1 for location in storage_locations
            if location.is_occupied
        )

        free_count = storage_locations.count() - occupied_count

        return Response({
            "total_locations": locations.count(),
            "total_storage": storage_locations.count(),
            "occupied_locations": occupied_count,
            "free_locations": free_count,
            "locations": serializer.data
        })

Create warehouse/urls.py


from django.urls import path

from .views import WarehouseLocationListView


urlpatterns = [
    path(
        "locations/",
        WarehouseLocationListView.as_view(),
        name="warehouse-locations"
    ),
]


Step - 7

Open config/urls.py and add the warehouse route.
from django.urls import path, include

urlpatterns = [
    # Your existing routes

    path(
        "api/warehouse/",
        include("warehouse.urls")
    ),
]

Step - 8
python manage.py runserver
GET http://127.0.0.1:8000/api/warehouse/locations/

Step 9 – Location Details API

Open warehouse/views.py.
from rest_framework.generics import RetrieveAPIView

open warehouse/urls.py.
from django.urls import path

from .views import (
    WarehouseLocationListView,
    WarehouseLocationDetailView,
)

class WarehouseLocationDetailView(RetrieveAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = WarehouseLocationSerializer

    queryset = WarehouseLocation.objects.select_related(
        "pallet"
    )
urlpatterns = [
    path(
        "locations/",
        WarehouseLocationListView.as_view(),
        name="warehouse-locations"
    ),

    path(
        "locations/<int:pk>/",
        WarehouseLocationDetailView.as_view(),
        name="warehouse-location-detail"
    ),
]

Send this request using Postman:
Get
http://127.0.0.1:8000/api/warehouse/locations/1/


Step 10 – Load Pallet API
Open warehouse/serializers.py.

class PalletCreateSerializer(serializers.ModelSerializer):

    location = serializers.PrimaryKeyRelatedField(
        queryset=WarehouseLocation.objects.filter(
            location_type="STORAGE"
        )
    )

    class Meta:
        model = Pallet
        fields = [
            "id",
            "pallet_number",
            "barcode",
            "product_name",
            "quantity",
            "location",
        ]

Open warehouse/views.py.
from django.db import transaction

from rest_framework import status
from rest_framework.exceptions import ValidationError

class LoadPalletView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = PalletCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        location = WarehouseLocation.objects.select_for_update().get(
            pk=serializer.validated_data["location"].pk
        )

        if hasattr(location, "pallet"):
            raise ValidationError({
                "location": "This location is already occupied."
            })

        pallet = serializer.save(location=location)

        return Response(
            {
                "message": "Pallet loaded successfully.",
                "pallet": PalletSerializer(pallet).data,
                "location": location.location_code,
            },
            status=status.HTTP_201_CREATED
        )

Also update the serializer imports at the top of views.py:
from .serializers import (
    WarehouseLocationSerializer,
    PalletSerializer,
    PalletCreateSerializer,
)

Open warehouse/urls.py.

from .views import LoadPalletView
Add this URL:

path(
    "load/",
    LoadPalletView.as_view(),
    name="load-pallet"
),

Step 11 – Unload Pallet API

Open warehouse/views.py.
Add this view below LoadPalletView:

class UnloadPalletView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        location_id = request.data.get("location")

        if not location_id:
            raise ValidationError({
                "location": "Location ID is required."
            })

        try:
            location = WarehouseLocation.objects.select_for_update().get(
                pk=location_id
            )
        except WarehouseLocation.DoesNotExist:
            raise ValidationError({
                "location": "Warehouse location not found."
            })

        if location.location_type != "STORAGE":
            raise ValidationError({
                "location": "Cannot unload pallets from transfer point."
            })

        try:
            pallet = Pallet.objects.get(location=location)
        except Pallet.DoesNotExist:
            raise ValidationError({
                "location": "This location is already empty."
            })

        pallet_number = pallet.pallet_number

        pallet.delete()

        return Response({
            "message": "Pallet unloaded successfully.",
            "pallet_number": pallet_number,
            "location": location.location_code,
            "status": "AVAILABLE"
        })

Open warehouse/urls.py.
from .views import UnloadPalletView
Add:
path(
    "unload/",
    UnloadPalletView.as_view(),
    name="unload-pallet"
),

http://127.0.0.1:8000/api/warehouse/unload/
{
    "location": 2
}


Step 12 - Initialize and verify the warehouse

After migrations, run the initialization command:

```powershell
python manage.py initialize_warehouse
```

The command creates all 25 positions (rows 1-5 and columns A-E). A1 is marked
as a transfer point and the remaining 24 positions are storage locations.
Re-running the command is safe: it creates missing locations and restores the
correct location type if an existing location has changed.

Step 13 - Register warehouse models in Django Admin

Open warehouse/admin.py and register both models:

```python
from django.contrib import admin
from .models import WarehouseLocation, Pallet


@admin.register(WarehouseLocation)
class WarehouseLocationAdmin(admin.ModelAdmin):
    list_display = ("location_code", "location_type", "is_occupied")
    list_filter = ("location_type",)
    ordering = ("row_number", "column_letter")


@admin.register(Pallet)
class PalletAdmin(admin.ModelAdmin):
    list_display = (
        "pallet_number",
        "barcode",
        "product_name",
        "quantity",
        "location",
    )
    search_fields = ("pallet_number", "barcode", "product_name")
```

Step 14 - Warehouse API summary

Warehouse read endpoints require authentication. Loading and unloading require
the Technician or Admin role; Auditors have read-only access. Send the access
token using the Bearer authorization header:

```text
Authorization: Bearer <access-token>
```

Available endpoints:

| Method | URL | Purpose |
| --- | --- | --- |
| GET | `/api/warehouse/locations/` | List locations and occupancy counts |
| GET | `/api/warehouse/locations/<id>/` | Retrieve one location |
| GET | `/api/warehouse/pallets/` | List pallets and their storage locations |
| GET | `/api/warehouse/pallets/<id>/` | Retrieve one pallet |
| GET | `/api/warehouse/pallets/barcode/?barcode=ABC123` | Look up one pallet by exact barcode |
| GET | `/api/warehouse/pallets/search/?q=ABC123` | Search pallet number, barcode, and product name |
<<<<<<< Updated upstream
| GET | `/api/warehouse/dashboard/` | Admin/Auditor warehouse summary, pallet list, and seven-day occupancy history |
| GET | `/api/warehouse/audit-logs/` | Admin/Auditor load and unload history |
| GET | `/api/warehouse/reports/inventory/` | Admin/Auditor inventory counts grouped by product |
| GET | `/api/warehouse/reports/activity/` | Admin/Auditor load/unload totals and daily activity |
| POST | `/api/warehouse/load/` | Load a pallet into a storage location |
| POST | `/api/warehouse/unload/` | Unload a pallet from a storage location |

Audit log entries are recorded in the same transaction as each successful
load/unload operation. They preserve the pallet details, storage location,
actor username, action, and timestamp, including after an unloaded pallet is
removed from current inventory. Only Admins and Auditors can view audit logs
and reports; Technicians cannot access these read-only review endpoints.

The dashboard endpoint is available to Admins and Auditors. It reports current
storage capacity, occupied/free locations, and pallet details. For each of the
last seven calendar days, completed dates use a saved daily snapshot (sample
rows are marked `source: "sample"`); today's point always uses live occupancy.
The history is a daily point-in-time count, not a daily average or movement
log.
=======
| GET | `/api/warehouse/dashboard/` | Operational summary for all roles; seven-day history for Admins/Auditors |
| GET | `/api/warehouse/audit-logs/` | Admin/Auditor load and unload history |
| GET | `/api/warehouse/reports/inventory/` | Admin/Auditor inventory counts grouped by product |
| GET | `/api/warehouse/reports/activity/` | Admin/Auditor load/unload totals and daily activity |
| POST | `/api/warehouse/load/` | Load a pallet into a storage location |
| POST | `/api/warehouse/unload/` | Unload a pallet from a storage location |

Audit log entries are recorded in the same transaction as each successful
load/unload operation. They preserve the pallet details, storage location,
actor username, action, and timestamp, including after an unloaded pallet is
removed from current inventory. Only Admins and Auditors can view audit logs
and reports; Technicians cannot access these read-only review endpoints.

The dashboard endpoint reports current storage capacity, occupied/free
locations, and pallet details to all authenticated roles. For Admins and
Auditors it also returns the seven-day occupancy history; Technicians receive
the operational summary without historical data. For each of the last seven
calendar days, completed dates use a saved daily snapshot (sample rows are
marked `source: "sample"`); today's point always uses live occupancy. The
history is a daily point-in-time count, not a daily average or movement log.
>>>>>>> Stashed changes

After initializing locations and loading any desired sample pallets, prepare
the seven-day history with:

```powershell
python manage.py seed_occupancy_history
```

The command is safe to rerun: it creates missing historical dates without
overwriting them and refreshes today's snapshot from current warehouse state.
On a fresh database, the previous six sample counts are reproducibly derived
from current occupancy using fixed offsets, bounded by storage capacity.

Pallet list, detail, and search endpoints require authentication. Search is
case-insensitive and accepts a non-empty `q` query parameter; it returns a
list, which is empty when there are no matches. Pallet responses include the
current `location_code`.

Load a pallet example:

```json
{
    "pallet_number": "PALLET-001",
    "barcode": "BARCODE-001",
    "product_name": "Rice",
    "quantity": 100,
    "location": 2
}
```

Unload a pallet example:

```json
{
    "location": 2
}
```

Locations are created in rows 1-5 and columns A-E. The only transfer point is
A1 (`row_number=1`, `column_letter=A`); pallets cannot be loaded or unloaded
at A1.

Step 15 - Run warehouse checks and tests

Run Django's system checks:

```powershell
python manage.py check
```

Run the test suite:

```powershell
python manage.py test
```

Warehouse tests cover location counts, pallet APIs, dashboard permissions and
history, audit logs, inventory/activity reports, loading into storage,
rejecting transfer locations, and unloading from storage.