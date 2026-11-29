from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import ListAPIView, RetrieveAPIView
from .models import (
    OccupancySnapshot,
    Pallet,
    WarehouseActivityLog,
    WarehouseLocation,
)
from .serializers import (
    PalletCreateSerializer,
    PalletSerializer,
    WarehouseActivityLogSerializer,
    WarehouseLocationSerializer,
)
from .permissions import IsAuditorOrAdmin, IsTechnicianOrAdmin
from django.db import transaction

from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError


def _record_pallet_activity(request, action, pallet, location):
    WarehouseActivityLog.objects.create(
        actor=request.user,
        actor_username=request.user.get_username(),
        action=action,
        pallet_number=pallet.pallet_number,
        barcode=pallet.barcode,
        product_name=pallet.product_name,
        quantity=pallet.quantity,
        location_code=location.location_code,
    )


class WarehouseLocationListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        locations = WarehouseLocation.objects.select_related(
            "pallet",
            "pallet__location",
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

class WarehouseLocationDetailView(RetrieveAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = WarehouseLocationSerializer

    queryset = WarehouseLocation.objects.select_related(
        "pallet",
        "pallet__location",
    )


class PalletListView(ListAPIView):

    permission_classes = [IsAuthenticated]
    serializer_class = PalletSerializer
    queryset = Pallet.objects.select_related("location").order_by("id")


class PalletDetailView(RetrieveAPIView):

    permission_classes = [IsAuthenticated]
    serializer_class = PalletSerializer
    queryset = Pallet.objects.select_related("location")


class PalletBarcodeLookupView(RetrieveAPIView):

    permission_classes = [IsAuthenticated]
    serializer_class = PalletSerializer

    def get_object(self):
        barcode = self.request.query_params.get("barcode", "").strip()
        if not barcode:
            raise ValidationError({
                "barcode": "A non-empty barcode is required."
            })

        try:
            return Pallet.objects.select_related("location").get(
                barcode=barcode
            )
        except Pallet.DoesNotExist as exc:
            raise NotFound("No pallet matches this barcode.") from exc


class PalletSearchView(ListAPIView):

    permission_classes = [IsAuthenticated]
    serializer_class = PalletSerializer
    queryset = Pallet.objects.select_related("location").order_by("id")

    def get_queryset(self):
        query = self.request.query_params.get("q", "").strip()
        if not query:
            raise ValidationError({
                "q": "A non-empty search query is required."
            })

        return self.queryset.filter(
            Q(pallet_number__icontains=query)
            | Q(barcode__icontains=query)
            | Q(product_name__icontains=query)
        )


class WarehouseDashboardView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.localdate()
        first_day = today - timedelta(days=6)
        total_storage = WarehouseLocation.objects.filter(
            location_type="STORAGE"
        ).count()
        occupied = Pallet.objects.filter(
            location__location_type="STORAGE"
        ).count()
        free = total_storage - occupied

        snapshots = {
            snapshot.snapshot_date: snapshot
            for snapshot in OccupancySnapshot.objects.filter(
                snapshot_date__gte=first_day,
                snapshot_date__lte=today,
            )
        }

        history = []
        if request.user.role in ("ADMIN", "AUDITOR"):
            for day_offset in range(7):
                snapshot_date = first_day + timedelta(days=day_offset)
                if snapshot_date == today:
                    history.append({
                        "date": snapshot_date,
                        "occupied_locations": occupied,
                        "free_locations": free,
                        "total_storage_locations": total_storage,
                        "source": "live",
                    })
                    continue

                snapshot = snapshots.get(snapshot_date)
                if snapshot is not None:
                    history.append({
                        "date": snapshot.snapshot_date,
                        "occupied_locations": snapshot.occupied_locations,
                        "free_locations": snapshot.free_locations,
                        "total_storage_locations": (
                            snapshot.total_storage_locations
                        ),
                        "source": (
                            "sample" if snapshot.is_sample else "snapshot"
                        ),
                    })

        return Response({
            "warehouse": {
                "total_locations": WarehouseLocation.objects.count(),
                "transfer_points": WarehouseLocation.objects.filter(
                    location_type="TRANSFER"
                ).count(),
                "total_storage_locations": total_storage,
                "occupied_locations": occupied,
                "free_locations": free,
            },
            "pallets": PalletSerializer(
                Pallet.objects.select_related("location").order_by(
                    "pallet_number"
                ),
                many=True,
            ).data,
            "occupancy_history": history,
        })


class WarehouseAuditLogView(ListAPIView):

    permission_classes = [IsAuthenticated, IsAuditorOrAdmin]
    serializer_class = WarehouseActivityLogSerializer
    queryset = WarehouseActivityLog.objects.all()


class InventoryReportView(APIView):

    permission_classes = [IsAuthenticated, IsAuditorOrAdmin]

    def get(self, request):
        total_storage = WarehouseLocation.objects.filter(
            location_type="STORAGE"
        ).count()
        occupied = Pallet.objects.filter(
            location__location_type="STORAGE"
        ).count()
        inventory = Pallet.objects.values("product_name").annotate(
            pallet_count=Count("id"),
            total_quantity=Sum("quantity"),
        ).order_by("product_name")
        total_quantity = Pallet.objects.aggregate(
            total=Sum("quantity")
        )["total"] or 0

        return Response({
            "summary": {
                "total_storage_locations": total_storage,
                "occupied_locations": occupied,
                "free_locations": total_storage - occupied,
                "pallet_count": Pallet.objects.count(),
                "total_quantity": total_quantity,
            },
            "products": inventory,
        })


class ActivityReportView(APIView):

    permission_classes = [IsAuthenticated, IsAuditorOrAdmin]

    def get(self, request):
        activities = WarehouseActivityLog.objects.all()
        totals = activities.aggregate(
            total_events=Count("id"),
            loads=Count("id", filter=Q(action="LOAD")),
            unloads=Count("id", filter=Q(action="UNLOAD")),
        )
        activity_by_day = (
            activities.annotate(day=TruncDate("occurred_at"))
            .values("day")
            .annotate(
                loads=Count("id", filter=Q(action="LOAD")),
                unloads=Count("id", filter=Q(action="UNLOAD")),
            )
            .order_by("day")
        )

        return Response({
            "summary": totals,
            "activity_by_day": activity_by_day,
        })


class LoadPalletView(APIView):

    permission_classes = [IsTechnicianOrAdmin]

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
        _record_pallet_activity(
            request,
            "LOAD",
            pallet,
            location,
        )

        return Response(
            {
                "message": "Pallet loaded successfully.",
                "pallet": PalletSerializer(pallet).data,
                "location": location.location_code,
            },
            status=status.HTTP_201_CREATED
        )

class UnloadPalletView(APIView):

    permission_classes = [IsTechnicianOrAdmin]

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
        _record_pallet_activity(
            request,
            "UNLOAD",
            pallet,
            location,
        )
        pallet.delete()

        return Response({
            "message": "Pallet unloaded successfully.",
            "pallet_number": pallet_number,
            "location": location.location_code,
            "status": "AVAILABLE"
        })