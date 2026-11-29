from django.urls import path

from .views import (
    WarehouseLocationListView,
    WarehouseLocationDetailView,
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


