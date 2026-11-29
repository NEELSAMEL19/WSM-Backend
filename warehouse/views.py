from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import RetrieveAPIView
from .models import WarehouseLocation, Pallet
from .serializers import (
    WarehouseLocationSerializer,
    PalletSerializer,
    PalletCreateSerializer,
)
from django.db import transaction

from rest_framework import status
from rest_framework.exceptions import ValidationError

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

class WarehouseLocationDetailView(RetrieveAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = WarehouseLocationSerializer

    queryset = WarehouseLocation.objects.select_related(
        "pallet"
    )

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