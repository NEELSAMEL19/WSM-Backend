from django.urls import path

from .views import ShuttleDetailView


urlpatterns = [
    path(
        "",
        ShuttleDetailView.as_view(),
        name="shuttle-detail"
    ),
]