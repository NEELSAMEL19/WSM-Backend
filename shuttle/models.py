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

