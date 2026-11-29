from django.urls import path

from .views import (
    WarehouseLocationListView,
    WarehouseLocationDetailView,
    PalletListView,
    PalletDetailView,
    PalletBarcodeLookupView,
    PalletSearchView,
    WarehouseDashboardView,
    WarehouseAuditLogView,
    InventoryReportView,
    ActivityReportView,
    LoadPalletView,
    UnloadPalletView,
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
    path(
        "pallets/search/",
        PalletSearchView.as_view(),
        name="pallet-search",
    ),
    path(
        "pallets/barcode/",
        PalletBarcodeLookupView.as_view(),
        name="pallet-barcode-lookup",
    ),
    path(
        "pallets/",
        PalletListView.as_view(),
        name="pallet-list",
    ),
    path(
        "pallets/<int:pk>/",
        PalletDetailView.as_view(),
        name="pallet-detail",
    ),
    path(
        "dashboard/",
        WarehouseDashboardView.as_view(),
        name="warehouse-dashboard",
    ),
    path(
        "audit-logs/",
        WarehouseAuditLogView.as_view(),
        name="warehouse-audit-logs",
    ),
    path(
        "reports/inventory/",
        InventoryReportView.as_view(),
        name="warehouse-inventory-report",
    ),
    path(
        "reports/activity/",
        ActivityReportView.as_view(),
        name="warehouse-activity-report",
    ),
    path(
        "load/",
        LoadPalletView.as_view(),
        name="load-pallet"
    ),
    path(
        "unload/",
        UnloadPalletView.as_view(),
        name="unload-pallet"
    ),
]


