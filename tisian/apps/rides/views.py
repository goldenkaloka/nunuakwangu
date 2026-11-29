import json
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import RideRequestForm
from .models import DriverProfile, Ride

ACTION_STATUS = {
    'arrived': Ride.Status.ARRIVED,
    'start': Ride.Status.IN_PROGRESS,
    'complete': Ride.Status.COMPLETED,
    'cancel': Ride.Status.CANCELLED,
}

DRIVER_NEXT_ACTIONS = {
    Ride.Status.ACCEPTED: [('arrived', 'I have arrived', 'emerald')],
    Ride.Status.ARRIVED: [('start', 'Start trip', 'emerald')],
    Ride.Status.IN_PROGRESS: [('complete', 'Complete trip', 'emerald')],
}

DAR_CENTER = (-6.7924, 39.2083)


def request_ride(request):
    form = RideRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cleaned = form.cleaned_data
        ride = Ride.objects.create(
            customer_name=cleaned['customer_name'],
            customer_phone=cleaned['customer_phone'],
            vehicle_type=cleaned['vehicle_type'],
            pickup_address=cleaned['pickup_address'],
            pickup_lat=cleaned['pickup_lat'],
            pickup_lng=cleaned['pickup_lng'],
            dropoff_address=cleaned['dropoff_address'],
            dropoff_lat=cleaned['dropoff_lat'],
            dropoff_lng=cleaned['dropoff_lng'],
            distance_km=form.distance_km,
            fare=form.fare,
        )
        messages.success(request, 'Request sent. We are finding a driver near you.')
        return redirect('rides:track', token=ride.token)

    fares = {
        key: {
            'label': conf['label'],
            'base': conf['base'],
            'per_km': conf['per_km'],
            'min': conf['min'],
        }
        for key, conf in settings.RIDE_FARES.items()
    }
    return render(request, 'rides/request.html', {
        'form': form,
        'fares_json': json.dumps(fares),
        'road_factor': settings.ROAD_DISTANCE_FACTOR,
        'map_center': json.dumps(list(DAR_CENTER)),
        'map_center_lat': DAR_CENTER[0],
        'map_center_lng': DAR_CENTER[1],
    })


def track(request, token):
    ride = get_object_or_404(Ride.objects.select_related('driver__user'), token=token)
    return render(request, 'rides/track.html', {
        'ride': ride,
        'driver': ride.driver,
    })


def status(request, token):
    ride = get_object_or_404(Ride.objects.select_related('driver__user'), token=token)
    driver = None
    if ride.driver is not None:
        driver = {
            'name': ride.driver.user.get_full_name(),
            'phone': ride.driver.user.phone,
            'vehicle': ride.driver.vehicle_label,
            'model': ride.driver.vehicle_model,
            'plate': ride.driver.plate_number,
            'color': ride.driver.color,
        }
    return JsonResponse({
        'status': ride.status,
        'status_label': ride.get_status_display(),
        'driver': driver,
        'can_cancel': ride.can_customer_cancel,
        'short_code': ride.short_code,
        'updated_at': ride.updated_at.isoformat(),
    })


@require_POST
def cancel(request, token):
    ride = get_object_or_404(Ride, token=token)
    if not ride.can_customer_cancel:
        messages.error(request, 'This trip can no longer be cancelled.')
    else:
        ride.transition(Ride.Status.CANCELLED)
        ride.save()
        messages.success(request, 'Trip cancelled.')
    return redirect('rides:track', token=ride.token)


def driver_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        profile = DriverProfile.objects.filter(user=request.user).first()
        if profile is None:
            messages.error(request, 'This account is not a driver account.')
            return redirect('landing')
        request.driver = profile
        return view(request, *args, **kwargs)

    return wrapper


@driver_required
def drive(request):
    profile = request.driver
    active_ride = profile.active_ride
    open_rides = []
    if active_ride is None:
        open_rides = Ride.objects.filter(
            status=Ride.Status.REQUESTED,
            vehicle_type=profile.vehicle_type,
        ).order_by('created_at')[:20]
    return render(request, 'rides/drive.html', {
        'driver': profile,
        'active_ride': active_ride,
        'open_rides': open_rides,
        'next_actions': DRIVER_NEXT_ACTIONS.get(
            active_ride.status, []
        ) if active_ride else [],
    })


@driver_required
@require_POST
def toggle_online(request):
    profile = request.driver
    profile.is_online = not profile.is_online
    profile.save(update_fields=['is_online'])
    messages.success(
        request,
        'You are online. Ride requests will appear here.'
        if profile.is_online else 'You are offline. You will not see ride requests.',
    )
    return redirect('rides:drive')


@driver_required
@require_POST
def accept(request, pk):
    profile = request.driver
    with transaction.atomic():
        ride = get_object_or_404(Ride.objects.select_for_update(), pk=pk)
        if ride.status != Ride.Status.REQUESTED:
            messages.error(request, 'This trip was already taken by another driver.')
        elif ride.vehicle_type != profile.vehicle_type:
            messages.error(request, 'Your vehicle type does not match this request.')
        elif profile.active_ride is not None:
            messages.error(request, 'You have a trip in progress. Finish it first.')
        else:
            ride.driver = profile
            ride.transition(Ride.Status.ACCEPTED)
            ride.save()
            messages.success(
                request,
                f'Trip #{ride.short_code} accepted. Customer: {ride.customer_phone}.',
            )
    return redirect('rides:drive')


@driver_required
@require_POST
def driver_status(request, pk):
    ride = get_object_or_404(Ride, pk=pk, driver=request.driver)
    target = ACTION_STATUS.get(request.POST.get('action'))
    if target is None:
        messages.error(request, 'Invalid action.')
        return redirect('rides:drive')
    try:
        ride.transition(target)
    except ValidationError:
        messages.error(request, 'That step is not possible in the current state.')
    else:
        ride.save()
        messages.success(request, f'Trip #{ride.short_code}: {ride.get_status_display()}.')
    return redirect('rides:drive')
