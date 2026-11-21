import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, Count

from apps.stores.models import Store, Banner
from apps.stores.models import StoreSubscriptionPayment
from apps.products.models import Product, Category
from apps.orders.models import Order, Wallet, Payout
from .forms import ProductForm, BannerForm, StoreSettingsForm

@login_required
def overview_view(request):
    try:
        store = request.user.store
    except Store.DoesNotExist:
        messages.warning(request, "Tafadhali kamilisha maelezo ya duka lako kwanza.")
        return redirect('accounts:register')

    # Metrics
    total_sales = store.orders.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_orders_count = store.orders.count()
    pending_orders_count = store.orders.filter(status='pending').count()
    products_count = store.products.count()
    
    # Recent orders
    recent_orders = store.orders.all()[:5]
    wallet, _ = Wallet.objects.get_or_create(store=store)

    context = {
        'store': store,
        'wallet': wallet,
        'total_sales': total_sales,
        'total_orders_count': total_orders_count,
        'pending_orders_count': pending_orders_count,
        'products_count': products_count,
        'recent_orders': recent_orders,
        'store_url': request.build_absolute_uri(store.get_absolute_url()),
    }
    return render(request, 'dashboard/overview.html', context)

# --- Products Views ---
@login_required
def products_list_view(request):
    store = request.user.store
    products = store.products.all().order_by('-created_at')
    return render(request, 'dashboard/products_list.html', {'store': store, 'products': products})

@login_required
def product_create_view(request):
    store = request.user.store
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, store=store)
        if form.is_valid():
            product = form.save(commit=False)
            product.store = store
            product.save()
            messages.success(request, f"Bidhaa ya '{product.name}' imeongezwa kikamilifu!")
            return redirect('dashboard:products_list')
    else:
        form = ProductForm(store=store)
    return render(request, 'dashboard/product_form.html', {'form': form, 'title': 'Ongeza Bidhaa Mpya', 'store': store})

@login_required
def product_edit_view(request, pk):
    store = request.user.store
    product = get_object_or_404(Product, pk=pk, store=store)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product, store=store)
        if form.is_valid():
            form.save()
            messages.success(request, f"Taarifa za '{product.name}' zimeboreshwa.")
            return redirect('dashboard:products_list')
    else:
        form = ProductForm(instance=product, store=store)
    return render(request, 'dashboard/product_form.html', {'form': form, 'title': f'Hariri: {product.name}', 'product': product, 'store': store})

@login_required
def product_delete_view(request, pk):
    store = request.user.store
    product = get_object_or_404(Product, pk=pk, store=store)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f"Bidhaa ya '{name}' imefutwa.")
    return redirect('dashboard:products_list')

# --- Banners Views ---
@login_required
def banners_list_view(request):
    store = request.user.store
    banners = store.banners.all()
    return render(request, 'dashboard/banners_list.html', {'store': store, 'banners': banners})

@login_required
def banner_create_view(request):
    store = request.user.store
    if request.method == 'POST':
        form = BannerForm(request.POST, request.FILES, store=store)
        if form.is_valid():
            banner = form.save(commit=False)
            banner.store = store
            banner.save()
            messages.success(request, "Bango la ofa limewekwa hewani!")
            return redirect('dashboard:banners_list')
    else:
        form = BannerForm(store=store)
    return render(request, 'dashboard/banner_form.html', {'form': form, 'title': 'Weka Bango Jipya la Ofa', 'store': store})

@login_required
def banner_delete_view(request, pk):
    store = request.user.store
    banner = get_object_or_404(Banner, pk=pk, store=store)
    if request.method == 'POST':
        banner.delete()
        messages.success(request, "Bango limefutwa.")
    return redirect('dashboard:banners_list')

# --- Orders Views ---
@login_required
def orders_list_view(request):
    store = request.user.store
    status_filter = request.GET.get('status')
    orders = store.orders.all()
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(request, 'dashboard/orders_list.html', {'store': store, 'orders': orders, 'current_status': status_filter})

@login_required
def order_detail_view(request, pk):
    store = request.user.store
    order = get_object_or_404(Order, pk=pk, store=store)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        new_payment_status = request.POST.get('payment_status')
        if new_status:
            order.status = new_status
        if new_payment_status:
            was_unpaid = order.payment_status != 'paid'
            order.payment_status = new_payment_status
            if new_payment_status == 'paid' and was_unpaid:
                from apps.orders.services import credit_order_to_wallet
                credit_order_to_wallet(order)
        order.save()
        messages.success(request, f"Hadhi ya oda #{order.order_number} imeboreshwa!")
        return redirect('dashboard:order_detail', pk=order.pk)

    # Format customer WhatsApp link
    clean_phone = "".join(filter(str.isdigit, order.customer_phone))
    if clean_phone.startswith('0'):
        clean_phone = '255' + clean_phone[1:]
    whatsapp_url = f"https://wa.me/{clean_phone}?text=Habari%20{order.customer_name},%20kuhusu%20oda%20yako%20#{order.order_number}%20kutoka%20{store.name}:"

    return render(request, 'dashboard/order_detail.html', {'store': store, 'order': order, 'customer_whatsapp_url': whatsapp_url})

# --- Wallet & Payouts Views ---
@login_required
def payouts_view(request):
    store = request.user.store
    wallet, _ = Wallet.objects.get_or_create(store=store)
    payouts = store.payouts.all()
    unsettled_orders = store.orders.filter(payment_status='paid', is_settled=False)

    if request.method == 'POST' and request.POST.get('action') == 'request_payout':
        from apps.orders.services import settle_store_payout
        payout, err = settle_store_payout(store)
        if err:
            messages.warning(request, err)
        else:
            messages.success(
                request,
                f"Malipo ya TZS {payout.net_amount:,.0f} yametumwa kikamilifu kwenye {payout.channel} ({payout.account_number})! Rejea: {payout.payout_reference}"
            )
        return redirect('dashboard:payouts')

    context = {
        'store': store,
        'wallet': wallet,
        'payouts': payouts,
        'unsettled_orders': unsettled_orders,
    }
    return render(request, 'dashboard/payouts.html', context)

# --- Settings View ---
@login_required
def settings_view(request):
    store = request.user.store
    if request.method == 'POST':
        form = StoreSettingsForm(request.POST, request.FILES, instance=store)
        if form.is_valid():
            form.save()
            messages.success(request, "Mipangilio ya duka lako imehifadhiwa kikamilifu!")
            return redirect('dashboard:settings')
    else:
        form = StoreSettingsForm(instance=store)
    return render(request, 'dashboard/settings.html', {'form': form, 'store': store})

# --- Subscription / Donate View ---
@login_required
def subscription_view(request):
    store = request.user.store
    from django.conf import settings as django_settings
    platform_support_phone = getattr(django_settings, 'PLATFORM_SUPPORT_PHONE', '0616622485')
    platform_donate_url = getattr(
        django_settings,
        'PLATFORM_DONATE_URL',
        'https://app.malipopay.co.tz/pay/donatenunuakwangu',
    )

    context = {
        'store': store,
        'platform_support_phone': platform_support_phone,
        'platform_donate_url': platform_donate_url,
    }
    return render(request, 'dashboard/subscription.html', context)

# --- PWA Endpoints ---
def manifest_view(request):
    """Manifest ya PWA ya muuzaji (seller dashboard)."""
    from django.templatetags.static import static as static_url

    manifest_data = {
        'id': '/dashboard/',
        'name': 'Nunua Kwangu — Muuzaji',
        'short_name': 'Nunua Kwangu',
        'description': 'Paneli ya muuzaji: duka, bidhaa, oda na malipo.',
        'start_url': '/dashboard/',
        'scope': '/dashboard/',
        'display': 'standalone',
        'orientation': 'portrait-primary',
        'background_color': '#FAF9F6',
        'theme_color': '#FFDD00',
        'lang': 'sw',
        'dir': 'ltr',
        'categories': ['business', 'shopping'],
        'icons': [
            {'src': static_url('pwa/icon-192.png'), 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': static_url('pwa/icon-512.png'), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': static_url('pwa/icon-maskable-512.png'), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
    }
    response = JsonResponse(manifest_data, content_type='application/manifest+json')
    response['Cache-Control'] = 'no-cache'
    return response


def service_worker_view(request):
    """Inatumikisha Service Worker halisi kutoka static/pwa/sw.js."""
    from pathlib import Path

    from django.conf import settings as django_settings

    sw_path = Path(django_settings.BASE_DIR) / 'static' / 'pwa' / 'sw.js'
    try:
        sw_code = sw_path.read_text(encoding='utf-8')
    except FileNotFoundError:
        sw_code = "self.addEventListener('install', () => self.skipWaiting());"
    response = HttpResponse(sw_code, content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache'
    return response


def offline_view(request):
    return render(request, 'dashboard/offline.html')
