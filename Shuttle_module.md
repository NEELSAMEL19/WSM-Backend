
Step 1 – Create Django app
python manage.py startapp shuttle

Step 2 – Register the app
Open config/settings.py.
Add shuttle to INSTALLED_APPS:

INSTALLED_APPS = [
    # Existing apps

    'accounts',
    'warehouse',
    'shuttle',
]


Step 3 – Create Shuttle Model
Open: shuttle/models.py


from django.db import models
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)


class Shuttle(models.Model):

    identifier = models.CharField(
        max_length=100,
        unique=True
    )

    status = models.CharField(
        max_length=50
    )

    battery_percentage = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    def __str__(self):
        return self.identifier

Step 4 – Create database migration
python manage.py makemigrations shuttle
python manage.py migrate


Step 5 – Create Shuttle Serializer
Open:

shuttle/serializers.py

from rest_framework import serializers

from .models import Shuttle


class ShuttleSerializer(serializers.ModelSerializer):

    class Meta:
        model = Shuttle
        fields = [
            "id",
            "identifier",
            "status",
            "battery_percentage",
        ]


Step 6 – Create Shuttle GET API
6.1 Open shuttle/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Shuttle
from .serializers import ShuttleSerializer


class ShuttleDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        shuttle = Shuttle.objects.first()

        if not shuttle:
            return Response({
                "message": "No shuttle found."
            }, status=404)

        serializer = ShuttleSerializer(shuttle)

        return Response(serializer.data)


Create shuttle/urls.py

from django.urls import path

from .views import ShuttleDetailView


urlpatterns = [
    path(
        "",
        ShuttleDetailView.as_view(),
        name="shuttle-detail"
    ),
]


Step 7 – Register the Shuttle URL

Open config/urls.py and add the shuttle route:

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/warehouse/", include("warehouse.urls")),
    path("api/shuttle/", include("shuttle.urls")),
]
```

Step 8 – Run the Shuttle API

Start the development server:

```powershell
python manage.py runserver
```

Send an authenticated GET request:

```text
GET http://127.0.0.1:8000/api/shuttle/
Authorization: Bearer <access-token>
```

The endpoint returns the first shuttle in the database. If no shuttle exists,
it returns HTTP 404:

```json
{
    "message": "No shuttle found."
}
```

Step 9 – Register the Shuttle model in Django Admin

Open shuttle/admin.py:

```python
from django.contrib import admin
from .models import Shuttle


@admin.register(Shuttle)
class ShuttleAdmin(admin.ModelAdmin):
    list_display = ("identifier", "status", "battery_percentage")
    list_filter = ("status",)
    search_fields = ("identifier",)
```

Step 10 – Verify the model

Open the Django shell:

```powershell
python manage.py shell
```

Check the shuttle table:

```python
from shuttle.models import Shuttle

print(Shuttle.objects.count())
print(Shuttle.objects.values(
    "identifier",
    "status",
    "battery_percentage",
))
```

Step 11 – Run Shuttle checks and tests

Run Django's system checks:

```powershell
python manage.py check
```

Run the focused Shuttle test suite:

```powershell
python manage.py test shuttle
```

The shuttle tests cover:

- Returning the first shuttle's details
- Returning the no-shuttle response
- Rejecting unauthenticated requests