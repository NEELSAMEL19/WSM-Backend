
from rest_framework import serializers
from .models import WarehouseActivityLog, WarehouseLocation, Pallet


class PalletSerializer(serializers.ModelSerializer):
    location_code = serializers.ReadOnlyField(
        source="location.location_code"
    )

    class Meta:
        model = Pallet
        fields = [
            "id",
            "pallet_number",
            "barcode",
            "product_name",
            "quantity",
            "location_code",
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


class WarehouseActivityLogSerializer(serializers.ModelSerializer):

    class Meta:
        model = WarehouseActivityLog
        fields = [
            "id",
            "action",
            "actor_username",
            "pallet_number",
            "barcode",
            "product_name",
            "quantity",
            "location_code",
            "occurred_at",
        ]