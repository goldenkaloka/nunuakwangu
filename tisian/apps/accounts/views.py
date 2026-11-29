from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.food.models import Restaurant
from apps.rides.models import DriverProfile

from .forms import DriverRegisterForm, PhoneLoginForm, RestaurantRegisterForm


def _redirect_for(user):
    if user.is_vendor:
        return redirect('vendor:dashboard')
    if user.is_driver:
        return redirect('rides:drive')
    return redirect('landing')


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_for(request.user)
    form = PhoneLoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['phone'],
            password=form.cleaned_data['password'],
        )
        if user is None:
            form.add_error(None, 'Invalid phone number or password.')
        else:
            login(request, user)
            messages.success(request, 'Welcome back!')
            return _redirect_for(user)
    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('landing')


def register_restaurant(request):
    form = RestaurantRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.create_user()
            Restaurant.objects.create(
                owner=user,
                name=form.cleaned_data['restaurant_name'],
                region=form.cleaned_data['region'],
                address=form.cleaned_data['address'],
                phone=user.phone,
                delivery_fee=form.cleaned_data['delivery_fee'],
                prep_time=form.cleaned_data['prep_time'],
            )
        login(request, user)
        messages.success(request, 'Your restaurant is open. Start adding dishes.')
        return redirect('vendor:dashboard')
    return render(request, 'accounts/register_restaurant.html', {'form': form})


def register_driver(request):
    form = DriverRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.create_user()
            DriverProfile.objects.create(
                user=user,
                vehicle_type=form.cleaned_data['vehicle_type'],
                vehicle_model=form.cleaned_data['vehicle_model'],
                plate_number=form.cleaned_data['plate_number'].upper(),
                color=form.cleaned_data['color'],
            )
        login(request, user)
        messages.success(request, 'Welcome, driver. Go online to receive ride requests.')
        return redirect('rides:drive')
    return render(request, 'accounts/register_driver.html', {'form': form})
