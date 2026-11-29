from django.contrib import admin
from django.urls import path, include

from .views import health_check

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', health_check, name='health-check'),
    path('api/auth/', include('accounts.urls')),
    path('api/users/', include('accounts.user_urls')),
    path("api/warehouse/", include("warehouse.urls")),
    path(
        "api/shuttle/",
        include("shuttle.urls")
    ),
]