
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('AUDITOR', 'Auditor'),
        ('TECHNICIAN', 'Technician'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='TECHNICIAN'
    )
    is_demo = models.BooleanField(default=False, editable=False)

    def __str__(self):
        return self.username
