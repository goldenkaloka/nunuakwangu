from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.orders.models import Order, Wallet
from apps.products.models import Category, Product, ProductImage
from apps.storefront.experiences import experience_cards, get_experience, is_valid_experience
from apps.storefront.views import render_store_home
from apps.stores.models import Banner, Store

from .forms import BannerForm, CategoryForm, ProductForm, StoreSettingsForm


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
def _resolve_category(form, store):
    """Category typed inline in the product form wins over the dropdown."""
    name = (form.cleaned_data.get('new_category') or '').strip()
    if not name:
        return form.cleaned_data.get('category')
    existing = Category.objects.filter(store=store, name__iexact=name).first()
    if existing:
        return existing
    category = Category(store=store, name=name)
    category.save()
    return category


def _save_gallery(product, files):
    for image in files or []:
        ProductImage.objects.create(product=product, image=image)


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
            product.category = _resolve_category(form, store)
            product.save()
            _save_gallery(product, form.cleaned_data.get('gallery_images'))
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
            product = form.save(commit=False)
            product.category = _resolve_category(form, store)
            product.save()
            if form.removed_gallery_ids:
                product.gallery_images.filter(id__in=form.removed_gallery_ids).delete()
            _save_gallery(product, form.cleaned_data.get('gallery_images'))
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

# --- Category Views ---
@login_required
def categories_list_view(request):
    store = request.user.store
    if request.method == 'POST':
        form = CategoryForm(request.POST, store=store)
        if form.is_valid():
            category = form.save(commit=False)
            category.store = store
            category.save()
            messages.success(request, f"Kategoria '{category.name}' imeongezwa!")
            return redirect('dashboard:categories_list')
    else:
        form = CategoryForm(store=store)

    categories = store.categories.annotate(product_count=Count('products')).order_by('name')
    return render(request, 'dashboard/categories_list.html', {
        'store': store,
        'categories': categories,
        'form': form,
    })

@login_required
def category_delete_view(request, pk):
    store = request.user.store
    category = get_object_or_404(Category, pk=pk, store=store)
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, f"Kategoria '{name}' imefutwa. Bidhaa zake bado zipo.")
    return redirect('dashboard:categories_list')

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
        if request.POST.get('action') == 'verify_otp':
            from apps.orders.services import verify_order_delivery_otp
            otp_code = request.POST.get('otp', '')
            order, verified, err = verify_order_delivery_otp(order.pk, otp_code)
            if verified:
                messages.success(request, f"OTP imethibitishwa! Malipo ya oda #{order.order_number} yamefunguliwa.")
            else:
                messages.error(request, err or "OTP si sahihi.")
            return redirect('dashboard:order_detail', pk=order.pk)

        new_status = request.POST.get('status')
        new_payment_status = request.POST.get('payment_status')
        if new_payment_status == 'paid' and order.payment_status != 'paid':
            messages.warning(request, "Malipo yote yanapitia mfumo wa Admin/Gateway na kuthibitishwa moja kwa moja.")
            return redirect('dashboard:order_detail', pk=order.pk)
        elif new_payment_status == 'refunded':
            messages.warning(request, "Marejesho ya fedha hufanywa na timu ya Nunua Kwangu. Wasiliana nasi badala ya kubadili hadhi hii.")
        elif new_payment_status:
            order.payment_status = new_payment_status
        if new_status:
            order.status = new_status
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

    from apps.orders.services import (
        payout_available_balance,
        payout_eligible_orders,
        payout_minimum,
        pending_payout_for_store,
        protected_held_orders,
    )

    unsettled_orders = payout_eligible_orders(store)
    held_orders = protected_held_orders(store)
    held_total = sum(o.seller_amount for o in held_orders)
    available_balance = payout_available_balance(store)
    minimum_payout = payout_minimum()
    pending_payout = pending_payout_for_store(store)

    if request.method == 'POST' and request.POST.get('action') == 'request_payout':
        from apps.orders.services import settle_store_payout

        payout, err = settle_store_payout(store)
        if err:
            messages.warning(request, err)
        elif payout.status == 'completed':
            messages.success(
                request,
                f"Malipo ya TZS {payout.net_amount:,.0f} yametumwa kikamilifu kwenye {payout.account_number}! Rejea: {payout.payout_reference}"
            )
        else:
            messages.info(
                request,
                f"Malipo ya TZS {payout.net_amount:,.0f} yametumwa na yanasindikwa "
                f"({payout.payout_reference}). Utapokea SMS baada ya kukamilika."
            )
        return redirect('dashboard:payouts')

    context = {
        'store': store,
        'wallet': wallet,
        'payouts': payouts,
        'unsettled_orders': unsettled_orders,
        'held_orders': held_orders,
        'held_total': held_total,
        'available_balance': available_balance,
        'minimum_payout': minimum_payout,
        'pending_payout': pending_payout,
        'can_request_payout': (
            available_balance >= minimum_payout and pending_payout is None
        ),
    }
    return render(request, 'dashboard/payouts.html', context)

# --- Storefront Experience / Appearance ---
@login_required
def appearance_view(request):
    store = request.user.store

    if request.method == 'POST':
        key = request.POST.get('experience', '')
        if not is_valid_experience(key):
            messages.error(request, "Chagua muonekano sahihi wa duka.")
        else:
            if store.experience != key:
                store.experience = key
                store.save(update_fields=['experience'])
                messages.success(
                    request,
                    f"Muonekano wa duka lako umebadilishwa kuwa {get_experience(key)['label']}. "
                    "Wateja watauona mabadiliko mara moja."
                )
            else:
                messages.info(
                    request,
                    f"Muonekano wa {get_experience(key)['label']} unaendelea kutumika."
                )
            return redirect('dashboard:appearance')

    cards = [
        {**card, 'preview_url': reverse('dashboard:appearance_preview', args=[card['key']])}
        for card in experience_cards()
    ]
    return render(request, 'dashboard/appearance.html', {
        'store': store,
        'current': get_experience(store.experience),
        'experience_cards': cards,
        'welcome': request.GET.get('welcome') == '1',
        'store_url': request.build_absolute_uri(store.get_absolute_url()),
    })


@login_required
def appearance_preview_view(request, key):
    """Preview an experience with the seller's real products, without saving."""
    if not is_valid_experience(key):
        raise Http404
    return render_store_home(
        request, request.user.store, experience_key=key, preview_mode=True
    )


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
    platform_donate_url = getattr(
        django_settings,
        'PLATFORM_DONATE_URL',
        'https://app.malipopay.co.tz/pay/donatenunuakwangu',
    )

    context = {
        'store': store,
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
        'background_color': '#f7f7ef',
        'theme_color': '#073b35',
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
