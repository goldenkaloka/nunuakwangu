import json

from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm
from .models import FoodOrder, FoodOrderItem, MenuItem, Restaurant


def restaurant_list(request):
    query = request.GET.get('q', '').strip()
    restaurants = Restaurant.objects.all()
    if query:
        restaurants = restaurants.filter(name__icontains=query) | restaurants.filter(
            description__icontains=query
        )
    return render(request, 'food/list.html', {
        'restaurants': restaurants.distinct(),
        'query': query,
    })


def restaurant_detail(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug)
    categories = restaurant.categories.prefetch_related('items')
    cart = Cart(request)
    return render(request, 'food/restaurant.html', {
        'restaurant': restaurant,
        'categories': categories,
        'cart': cart,
        'cart_lines': cart.lines() if cart.restaurant_id == restaurant.pk else [],
    })


@require_POST
def cart_add(request, item_id):
    item = get_object_or_404(MenuItem.objects.select_related('category'), pk=item_id)
    if not item.is_available:
        messages.error(request, 'This item is currently unavailable.')
    else:
        qty = request.POST.get('qty', 1)
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            qty = 1
        Cart(request).add(item, qty)
        messages.success(request, f'{item.name} added to your cart.')
    return redirect('food:restaurant', slug=item.category.restaurant.slug)


@require_POST
def cart_update(request, item_id):
    qty = request.POST.get('qty', 1)
    try:
        qty = int(qty)
    except (TypeError, ValueError):
        qty = 1
    cart = Cart(request)
    cart.set_quantity(item_id, qty)
    next_url = request.POST.get('next')
    return redirect(next_url or 'food:checkout')


@require_POST
def cart_remove(request, item_id):
    cart = Cart(request)
    cart.remove(item_id)
    next_url = request.POST.get('next')
    return redirect(next_url or 'food:checkout')


def checkout(request):
    cart = Cart(request)
    restaurant = cart.restaurant
    lines = cart.lines()
    if not restaurant or not lines:
        messages.info(request, 'Your cart is empty. Choose some food first.')
        return redirect('food:list')
    if not restaurant.is_open:
        messages.error(request, 'This restaurant is closed right now. Please choose another.')
        return redirect('food:list')

    subtotal = cart.subtotal()
    if subtotal < restaurant.min_order:
        messages.error(
            request,
            f'Minimum order is TZS {restaurant.min_order:,}. Add a little more.',
        )
        return redirect('food:restaurant', slug=restaurant.slug)

    form = CheckoutForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            order = FoodOrder.objects.create(
                restaurant=restaurant,
                customer_name=data['customer_name'],
                customer_phone=data['customer_phone'],
                region=data['region'],
                delivery_address=data['delivery_address'],
                lat=data['lat'],
                lng=data['lng'],
                notes=data['notes'],
                payment_method=data['payment_method'],
                subtotal=subtotal,
                delivery_fee=restaurant.delivery_fee,
                total=subtotal + restaurant.delivery_fee,
            )
            FoodOrderItem.objects.bulk_create([
                FoodOrderItem(
                    order=order,
                    item_name=line['item'].name,
                    unit_price=line['item'].price,
                    quantity=line['qty'],
                )
                for line in lines
            ])
        cart.clear()
        return redirect('food:order_track', token=order.token)

    return render(request, 'food/checkout.html', {
        'form': form,
        'restaurant': restaurant,
        'lines': lines,
        'subtotal': subtotal,
        'delivery_fee': restaurant.delivery_fee,
        'total': subtotal + restaurant.delivery_fee,
        'cart': cart,
        'map_center': json.dumps(
            [restaurant.lat, restaurant.lng]
            if restaurant.lat and restaurant.lng
            else [-6.7924, 39.2083]
        ),
    })


def order_track(request, token):
    order = get_object_or_404(
        FoodOrder.objects.select_related('restaurant').prefetch_related('items'),
        token=token,
    )
    return render(request, 'food/order_track.html', {'order': order})


def order_status(request, token):
    order = get_object_or_404(FoodOrder, token=token)
    return JsonResponse({
        'status': order.status,
        'status_label': order.get_status_display(),
        'updated_at': order.updated_at.isoformat(),
        'can_cancel': order.status == FoodOrder.Status.PENDING,
        'short_code': order.short_code,
    })


@require_POST
def order_cancel(request, token):
    order = get_object_or_404(FoodOrder, token=token)
    if order.status == FoodOrder.Status.PENDING:
        order.status = FoodOrder.Status.CANCELLED
        order.save(update_fields=['status', 'updated_at'])
        messages.success(request, 'Order cancelled.')
    else:
        messages.error(request, 'This order can no longer be cancelled.')
    return redirect('food:order_track', token=token)
