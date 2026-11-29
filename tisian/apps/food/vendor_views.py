from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import MenuCategoryForm, MenuItemForm, RestaurantSettingsForm
from .models import FoodOrder, MenuCategory, MenuItem, Restaurant

ORDER_FLOW = {
    FoodOrder.Status.PENDING: {FoodOrder.Status.ACCEPTED, FoodOrder.Status.CANCELLED},
    FoodOrder.Status.ACCEPTED: {FoodOrder.Status.PREPARING, FoodOrder.Status.CANCELLED},
    FoodOrder.Status.PREPARING: {FoodOrder.Status.ON_THE_WAY, FoodOrder.Status.CANCELLED},
    FoodOrder.Status.ON_THE_WAY: {FoodOrder.Status.DELIVERED},
}


def vendor_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        restaurant = Restaurant.objects.filter(owner=request.user).first()
        if restaurant is None:
            messages.error(request, 'This account has no restaurant.')
            return redirect('landing')
        request.restaurant = restaurant
        return view(request, *args, **kwargs)

    return wrapper


@vendor_required
def dashboard(request):
    restaurant = request.restaurant
    today = timezone.localdate()
    orders = FoodOrder.objects.filter(restaurant=restaurant)
    todays = orders.filter(created_at__date=today)
    revenue = todays.filter(status=FoodOrder.Status.DELIVERED).aggregate(
        total=Sum('total')
    )['total'] or 0
    return render(request, 'vendor/dashboard.html', {
        'restaurant': restaurant,
        'orders_today': todays.count(),
        'revenue_today': revenue,
        'pending_count': orders.filter(status=FoodOrder.Status.PENDING).count(),
        'active_count': orders.filter(
            status__in=[
                FoodOrder.Status.ACCEPTED,
                FoodOrder.Status.PREPARING,
                FoodOrder.Status.ON_THE_WAY,
            ]
        ).count(),
        'recent_orders': orders.select_related('restaurant')[:6],
        'menu_items_count': MenuItem.objects.filter(category__restaurant=restaurant).count(),
        'today': today,
    })


@vendor_required
@require_POST
def toggle_open(request):
    restaurant = request.restaurant
    restaurant.is_open = not restaurant.is_open
    restaurant.save(update_fields=['is_open'])
    messages.success(
        request,
        'Restaurant is open. Customers can order now.'
        if restaurant.is_open else 'Restaurant closed for now.',
    )
    return redirect('vendor:dashboard')


@vendor_required
def orders(request):
    restaurant = request.restaurant
    status = request.GET.get('status', '')
    qs = restaurant.orders.all()
    if status in FoodOrder.Status.values:
        qs = qs.filter(status=status)
    return render(request, 'vendor/orders.html', {
        'restaurant': restaurant,
        'orders': qs[:60],
        'active_status': status,
        'statuses': FoodOrder.Status.choices,
    })


@vendor_required
def order_detail(request, pk):
    order = get_object_or_404(
        FoodOrder.objects.select_related('restaurant').prefetch_related('items'),
        pk=pk,
        restaurant=request.restaurant,
    )
    allowed = ORDER_FLOW.get(order.status, set())
    return render(request, 'vendor/order_detail.html', {
        'restaurant': request.restaurant,
        'order': order,
        'allowed_statuses': [
            (status, label) for status, label in FoodOrder.Status.choices
            if status in allowed
        ],
    })


@vendor_required
@require_POST
def update_order_status(request, pk):
    order = get_object_or_404(FoodOrder, pk=pk, restaurant=request.restaurant)
    new_status = request.POST.get('status')
    allowed = ORDER_FLOW.get(order.status, set())
    if new_status in allowed:
        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Order #{order.short_code}: {order.get_status_display()}.')
    else:
        messages.error(request, 'That step is not possible in the current state.')
    return redirect('vendor:order_detail', pk=order.pk)


@vendor_required
def menu(request):
    restaurant = request.restaurant
    categories = restaurant.categories.prefetch_related('items')
    return render(request, 'vendor/menu.html', {
        'restaurant': restaurant,
        'categories': categories,
        'category_form': MenuCategoryForm(),
    })


@vendor_required
@require_POST
def category_create(request):
    form = MenuCategoryForm(request.POST)
    if form.is_valid():
        category = form.save(commit=False)
        category.restaurant = request.restaurant
        category.save()
        messages.success(request, 'Category added.')
    else:
        messages.error(request, 'Invalid category name.')
    return redirect('vendor:menu')


@vendor_required
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(
        MenuCategory, pk=pk, restaurant=request.restaurant
    )
    category.delete()
    messages.success(request, 'Category removed.')
    return redirect('vendor:menu')


@vendor_required
def item_create(request):
    restaurant = request.restaurant
    if not restaurant.categories.exists():
        messages.info(request, 'Start by creating a menu category.')
        return redirect('vendor:menu')
    initial = {}
    category_id = request.GET.get('category')
    if category_id and restaurant.categories.filter(pk=category_id).exists():
        initial['category'] = category_id
    form = MenuItemForm(
        request.POST or None,
        request.FILES or None,
        restaurant=restaurant,
        initial=initial,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Item added to the menu.')
        return redirect('vendor:menu')
    return render(request, 'vendor/item_form.html', {
        'restaurant': restaurant,
        'form': form,
        'title': 'Add item',
    })


@vendor_required
def item_edit(request, pk):
    restaurant = request.restaurant
    item = get_object_or_404(MenuItem, pk=pk, category__restaurant=restaurant)
    form = MenuItemForm(
        request.POST or None,
        request.FILES or None,
        instance=item,
        restaurant=restaurant,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Item saved.')
        return redirect('vendor:menu')
    return render(request, 'vendor/item_form.html', {
        'restaurant': restaurant,
        'form': form,
        'title': f'Edit {item.name}',
    })


@vendor_required
@require_POST
def item_delete(request, pk):
    item = get_object_or_404(MenuItem, pk=pk, category__restaurant=request.restaurant)
    item.delete()
    messages.success(request, 'Item removed.')
    return redirect('vendor:menu')


@vendor_required
def settings_view(request):
    restaurant = request.restaurant
    form = RestaurantSettingsForm(
        request.POST or None, request.FILES or None, instance=restaurant
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Settings saved.')
        return redirect('vendor:settings')
    return render(request, 'vendor/settings.html', {
        'restaurant': restaurant,
        'form': form,
    })
