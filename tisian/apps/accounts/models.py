from django.contrib.auth.models import AbstractUser
from django.db import models

from .utils import normalize_phone


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = 'customer', 'Customer'
        VENDOR = 'vendor', 'Restaurant'
        DRIVER = 'driver', 'Driver'

    phone = models.CharField('phone number', max_length=20, unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CUSTOMER)

    REQUIRED_FIELDS = ['phone']

    def save(self, *args, **kwargs):
        self.phone = normalize_phone(self.phone)
        if not self.username:
            self.username = self.phone
        super().save(*args, **kwargs)

    def get_full_name(self):
        full = f'{self.first_name} {self.last_name}'.strip()
        return full or self.phone

    @property
    def is_vendor(self):
        return self.role == self.Role.VENDOR

    @property
    def is_driver(self):
        return self.role == self.Role.DRIVER
