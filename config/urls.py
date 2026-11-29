from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/users/', include('accounts.user_urls')),
    path("api/warehouse/", include("warehouse.urls")),
    path(
        "api/shuttle/",
        include("shuttle.urls")
    ),
]