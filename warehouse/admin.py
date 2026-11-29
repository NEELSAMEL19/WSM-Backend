from django.contrib import admin
from .models import WarehouseLocation, Pallet


@admin.register(WarehouseLocation)
class WarehouseLocationAdmin(admin.ModelAdmin):
    list_display = ("location_code", "location_type", "is_occupied")
    list_filter = ("location_type",)
    ordering = ("row_number", "column_letter")


@admin.register(Pallet)
class PalletAdmin(admin.ModelAdmin):
    list_display = ("pallet_number", "barcode", "product_name", "quantity", "location")
    search_fields = ("pallet_number", "barcode", "product_name")
