from django.shortcuts import render

from apps.food.models import Restaurant
from apps.rides.models import DriverProfile


def landing(request):
    restaurants = Restaurant.objects.filter(is_open=True)[:3]
    return render(request, 'landing.html', {
        'restaurants': restaurants,
        'restaurant_count': Restaurant.objects.filter(is_open=True).count(),
        'online_drivers_count': DriverProfile.objects.filter(is_online=True).count(),
    })
