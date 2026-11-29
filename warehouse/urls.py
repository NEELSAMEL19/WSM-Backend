from django.urls import path

from .views import (
    WarehouseLocationListView,
    WarehouseLocationDetailView,
    PalletListView,
    PalletDetailView,
    PalletSearchView,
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


