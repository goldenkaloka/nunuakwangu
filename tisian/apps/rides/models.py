import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def _new_token():
    return uuid.uuid4().hex


class DriverProfile(models.Model):
    class Vehicle(models.TextChoices):
        BODABODA = 'bodaboda', 'Bodaboda (motorcycle)'
        BAJAJI = 'bajaji', 'Bajaji (tuk-tuk)'
        CAR = 'car', 'Car'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='driver_profile'
    )
    vehicle_type = models.CharField(max_length=10, choices=Vehicle.choices)
    vehicle_model = models.CharField(max_length=80)
    plate_number = models.CharField(max_length=20)
    color = models.CharField(max_length=40, blank=True)
    seats = models.PositiveSmallIntegerField(default=4)
    is_online = models.BooleanField(default=False)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    location_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.get_full_name()} - {self.plate_number}'

    @property
    def active_ride(self):
        return self.rides.filter(status__in=Ride.ACTIVE_STATUSES).first()

    @property
    def vehicle_label(self):
        return self.get_vehicle_type_display()


class Ride(models.Model):
    class Status(models.TextChoices):
        REQUESTED = 'requested', 'Requested'
        ACCEPTED = 'accepted', 'Driver accepted'
        ARRIVED = 'arrived', 'Driver arrived'
        IN_PROGRESS = 'in_progress', 'In progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    ACTIVE_STATUSES = [Status.ACCEPTED, Status.ARRIVED, Status.IN_PROGRESS]

    STATUS_STEPS = [
        (Status.REQUESTED, 'Request sent'),
        (Status.ACCEPTED, 'Driver accepted'),
        (Status.ARRIVED, 'Driver arrived'),
        (Status.IN_PROGRESS, 'Trip in progress'),
        (Status.COMPLETED, 'Completed'),
    ]

    FLOW = {
        Status.REQUESTED: {Status.ACCEPTED, Status.CANCELLED},
        Status.ACCEPTED: {Status.ARRIVED, Status.CANCELLED},
        Status.ARRIVED: {Status.IN_PROGRESS, Status.CANCELLED},
        Status.IN_PROGRESS: {Status.COMPLETED},
    }

    token = models.CharField(max_length=32, unique=True, default=_new_token, editable=False)
    customer_name = models.CharField(max_length=100)
    customer_phone = models.CharField(max_length=20)
    vehicle_type = models.CharField(max_length=10, choices=DriverProfile.Vehicle.choices)
    pickup_address = models.CharField(max_length=240)
    pickup_lat = models.FloatField()
    pickup_lng = models.FloatField()
    dropoff_address = models.CharField(max_length=240)
    dropoff_lat = models.FloatField()
    dropoff_lng = models.FloatField()
    distance_km = models.DecimalField(max_digits=6, decimal_places=2)
    fare = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.REQUESTED)
    driver = models.ForeignKey(
        DriverProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='rides'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    arrived_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'#{self.short_code} {self.pickup_address} -> {self.dropoff_address}'

    @property
    def short_code(self):
        return self.token[:6].upper()

    @property
    def can_customer_cancel(self):
        return self.status in {
            self.Status.REQUESTED, self.Status.ACCEPTED, self.Status.ARRIVED
        }

    @property
    def steps(self):
        order = [s for s, _ in self.STATUS_STEPS]
        idx = order.index(self.status) if self.status in order else -1
        return [
            (s, label, order.index(s) <= idx)
            for s, label in self.STATUS_STEPS
        ]

    def transition(self, new_status):
        allowed = self.FLOW.get(self.status, set())
        if new_status not in allowed:
            raise ValidationError(
                f'Haiwezi kutoka {self.get_status_display()} kwenda {new_status}.'
            )
        self.status = new_status
        stamp = {
            self.Status.ACCEPTED: 'accepted_at',
            self.Status.ARRIVED: 'arrived_at',
            self.Status.IN_PROGRESS: 'started_at',
            self.Status.COMPLETED: 'completed_at',
            self.Status.CANCELLED: 'cancelled_at',
        }.get(new_status)
        if stamp:
            setattr(self, stamp, timezone.now())
