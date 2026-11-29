from django.contrib import admin

from .models import DriverProfile, Ride


@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):
    list_display = ('plate_number', 'vehicle_type', 'vehicle_model', 'user', 'is_online')
    list_filter = ('vehicle_type', 'is_online')
    search_fields = ('plate_number', 'user__phone', 'user__first_name', 'user__last_name')


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    list_display = ('short_code', 'customer_name', 'vehicle_type', 'fare', 'status', 'driver', 'created_at')
    list_filter = ('status', 'vehicle_type')
    search_fields = ('token', 'customer_name', 'customer_phone', 'pickup_address', 'dropoff_address')
    readonly_fields = ('token', 'created_at', 'updated_at')
