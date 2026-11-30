from django.conf import settings
from django.contrib import messages
from django.db.models import F, Q
from django.http import (
    Http404,
    HttpResponsePermanentRedirect,
    HttpResponseRedirect,
    JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.accounts.utils import normalize_tz_phone, phones_match
from apps.gateways.payments import get_payment_gateway, payment_gateway_is_live
from apps.orders.cart import Cart
from apps.orders.models import Order, OrderItem
from apps.orders.services import confirm_order_payment
from apps.orders.utils import generate_whatsapp_order_link
from apps.products.models import Product
from apps.stores.models import Store
from nunua_kwangu.seo import json_ld

from .experiences import get_experience


def _absolute(url):
    if not url:
        return None
    if url.startswith('http://') or url.startswith('https://'):
        return url
    return f"{settings.BASE_URL.rstrip('/')}{url}"


def _clip(text, limit=155):
    text = ' '.join((text or '').split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + '...'


def _store_url(store):
    return f"{settings.BASE_URL.rstrip('/')}/store/{store.slug}/"


def legacy_at_store_redirect(request, slug, rest=''):
    """Old /@slug/ links (shared on social) are redirected to the plain /store/slug/ URL."""
    target = reverse('storefront:store_home', args=[slug])
    if rest and rest != '/':
        target = target.rstrip('/') + rest
    query = request.META.get('QUERY_STRING')
    if query:
        target = f'{target}?{query}'

    response = HttpResponsePermanentRedirect(target)
    if request.method not in ('GET', 'HEAD'):
        response.status_code = 308
    return response


def product_short_link_view(request, code):
    """Short product link used in bios, chats and live captions."""
    normalized = code.strip().upper()
    if not normalized.startswith('NK'):
        raise Http404
    try:
        product_id = int(normalized[2:])
    except ValueError as exc:
        raise Http404 from exc

    product = get_object_or_404(
        Product.objects.select_related('store'),
        pk=product_id,
        is_active=True,
        store__is_active=True,
    )
    target = product.get_absolute_url()
    params = request.GET.copy()
    params.setdefault('src', 'link')
    return HttpResponseRedirect(f'{target}?{params.urlencode()}')


def _store_same_as(store):
    links = []
    if store.instagram_handle:
        links.append(f"https://instagram.com/{store.instagram_handle.lstrip('@')}")
    if store.tiktok_handle:
        links.append(f"https://tiktok.com/@{store.tiktok_handle.lstrip('@')}")
    return links


def _store_schema(store, description):
    schema = {
        '@context': 'https://schema.org',
        '@type': 'Store',
        'name': store.name,
        'url': _store_url(store),
        'description': description,
    }
    if store.logo:
        schema['image'] = _absolute(store.logo.url)
    if store.location:
        schema['address'] = store.location
    if store.whatsapp_number:
        schema['telephone'] = f"+{store.whatsapp_number.lstrip('+')}"
    same_as = _store_same_as(store)
    if same_as:
        schema['sameAs'] = same_as
    return schema


def store_home_view(request, slug):
    # Handle both '@slug' or bare 'slug'
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)

    # Increment views
    Store.objects.filter(id=store.id).update(views_count=F('views_count') + 1)

    return render_store_home(request, store)


def render_store_home(request, store, experience_key=None, preview_mode=False):
    """Render a storefront using the store's experience (or a preview override)."""
    experience = get_experience(experience_key or store.experience)

    banners = store.banners.filter(is_active=True)
    categories = store.categories.all()
    featured_qs = store.products.filter(is_active=True, is_featured=True)
    featured_products = featured_qs[:5]
    # Brand lists featured products once; the untuned "all products" grid shows only the rest.
    remaining_products = store.products.filter(is_active=True).exclude(
        id__in=featured_qs.values_list('id', flat=True)
    )

    category_slug = request.GET.get('cat')
    search_query = request.GET.get('q', '').strip()
    sort_option = request.GET.get('sort', '')

    products = store.products.filter(is_active=True)
    if category_slug:
        products = products.filter(category__slug=category_slug)
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    if sort_option == 'price_asc':
        products = products.order_by('price')
    elif sort_option == 'price_desc':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    cart = Cart(request, store.id)

    description = _clip(
        store.bio
        or f"Nunua {store.name} mtandaoni. Bidhaa halisi, bei nafuu na oda kupitia WhatsApp na mobile money."
    )
    request.seo = {
        'title': f"{store.name} - Nunua Mtandaoni | Nunua Kwangu",
        'description': description,
        'canonical': _store_url(store),
        'og_type': 'website',
        'image': _absolute(store.logo.url) if store.logo else None,
    }
    if search_query or category_slug or sort_option:
        request.seo['robots'] = 'noindex, follow'
    if preview_mode:
        request.seo['robots'] = 'noindex, nofollow'

    context = {
        'store': store,
        'banners': banners,
        'categories': categories,
        'products': products,
        'featured_products': featured_products,
        'remaining_products': remaining_products,
        'selected_cat': category_slug,
        'search_query': search_query,
        'sort_option': sort_option,
        'cart': cart,
        'experience': experience,
        'preview_mode': preview_mode,
        'structured_data': json_ld(_store_schema(store, description)),
    }
    return render(request, 'storefront/store_home.html', context)

def product_detail_view(request, slug, product_slug):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    product = get_object_or_404(
        Product.objects.prefetch_related('gallery_images'),
        store=store,
        slug=product_slug,
        is_active=True,
    )

    # Increment product views
    Product.objects.filter(id=product.id).update(views_count=F('views_count') + 1)

    cart = Cart(request, store.id)
    related_products = store.products.filter(is_active=True).exclude(id=product.id)[:4]

    description = _clip(
        product.description
        or f"Nunua {product.name} kutoka {store.name} kwa TZS {product.final_price:,.0f}. Oda mtandaoni kwa mobile money au WhatsApp."
    )
    product_url = f"{settings.BASE_URL.rstrip('/')}/store/{store.slug}/p/{product.slug}/"
    store_url = _store_url(store)
    images = []
    if product.main_image:
        images.append(_absolute(product.main_image.url))
    for gallery in product.gallery_images.all()[:3]:
        if gallery.image:
            images.append(_absolute(gallery.image.url))

    request.seo = {
        'title': f"{product.name} - TZS {product.final_price:,.0f} | {store.name}",
        'description': description,
        'canonical': product_url,
        'og_type': 'product',
        'image': images[0] if images else None,
    }

    product_schema = {
        '@type': 'Product',
        'name': product.name,
        'url': product_url,
        'description': (product.description or description).strip(),
        'sku': f'{store.slug}-{product.pk}',
        'brand': {'@type': 'Brand', 'name': store.name},
        'offers': {
            '@type': 'Offer',
            'url': product_url,
            'priceCurrency': 'TZS',
            'price': float(product.final_price),
            'availability': (
                'https://schema.org/InStock'
                if product.in_stock
                else 'https://schema.org/OutOfStock'
            ),
            'itemCondition': 'https://schema.org/NewCondition',
            'seller': {'@type': 'Organization', 'name': store.name},
        },
    }
    if images:
        product_schema['image'] = images

    breadcrumbs = {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {
                '@type': 'ListItem',
                'position': 1,
                'name': 'Nunua Kwangu',
                'item': f"{settings.BASE_URL.rstrip('/')}/",
            },
            {
                '@type': 'ListItem',
                'position': 2,
                'name': store.name,
                'item': store_url,
            },
            {
                '@type': 'ListItem',
                'position': 3,
                'name': product.name,
                'item': product_url,
            },
        ],
    }

    experience = get_experience(store.experience)
    return render(request, experience['product_template'], {
        'store': store,
        'product': product,
        'cart': cart,
        'related_products': related_products,
        'experience': experience,
        'structured_data': json_ld({
            '@context': 'https://schema.org',
            '@graph': [product_schema, breadcrumbs],
        }),
    })

def cart_add_view(request, slug, product_id):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    product = get_object_or_404(Product, id=product_id, store=store, is_active=True)

    cart = Cart(request, store.id)
    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest'
        or request.GET.get('ajax') == '1'
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, quantity)

    in_cart = cart.cart.get(str(product.id), {}).get('quantity', 0)
    available = max(0, product.stock - in_cart)

    if available <= 0:
        message = f"'{product.name}' imeisha stoo."
        if is_ajax:
            return JsonResponse({
                'status': 'error',
                'message': message,
                'cart_count': len(cart),
                'cart_total': float(cart.get_total_price()),
            }, status=400)
        messages.error(request, message)
        return redirect('storefront:store_home', slug=store.slug)

    requested = quantity
    quantity = min(quantity, available)
    cart.add(product=product, quantity=quantity)

    if quantity < requested:
        message = f"Tumeweka {quantity} pekee — ndiyo iliyobaki stoo ya '{product.name}'."
    else:
        message = f"'{product.name}' imeongezwa kwenye cart!"

    if is_ajax:
        return JsonResponse({
            'status': 'success',
            'cart_count': len(cart),
            'cart_total': float(cart.get_total_price()),
            'message': message,
        })

    messages.success(request, message)
    return redirect('storefront:store_home', slug=store.slug)

def cart_remove_view(request, slug, product_id):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    product = get_object_or_404(Product, id=product_id, store=store)

    cart = Cart(request, store.id)
    cart.remove(product)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success',
            'cart_count': len(cart),
            'cart_total': float(cart.get_total_price()),
        })

    return redirect('storefront:checkout', slug=store.slug)

def cart_clear_view(request, slug):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    cart = Cart(request, store.id)
    cart.clear()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('ajax') == '1':
        return JsonResponse({
            'status': 'success',
            'cart_count': 0,
            'cart_total': 0.0,
            'message': 'Kapu lako limefutwa kikamilifu.'
        })

    messages.info(request, "Kapu lako limefutwa kikamilifu.")
    return redirect('storefront:store_home', slug=store.slug)

def checkout_view(request, slug):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    request.seo = {'robots': 'noindex, nofollow'}
    cart = Cart(request, store.id)
    gateway_live = payment_gateway_is_live()

    if len(cart) == 0:
        messages.info(request, "Cart yako iko wazi. Chagua bidhaa kwanza.")
        return redirect('storefront:store_home', slug=store.slug)

    if request.method == 'POST':
        customer_name = request.POST.get('customer_name', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()
        delivery_region = request.POST.get('delivery_region', 'Dar es Salaam').strip()
        delivery_district = request.POST.get('delivery_district', '').strip()
        delivery_address = request.POST.get('delivery_address', '').strip()
        payment_method = 'mobile_money'
        notes = request.POST.get('notes', '').strip()

        if not customer_name or not customer_phone or not delivery_address:
            messages.error(request, "Tafadhali jaza taarifa zote muhimu (Jina, Simu, Mahali pa kuletewa).")
            return render(request, 'storefront/checkout.html', {
                'store': store,
                'cart': cart,
                'gateway_live': gateway_live,
            })

        normalized_phone = normalize_tz_phone(customer_phone)
        if not normalized_phone:
            messages.error(request, "Weka namba sahihi ya simu (mfano 0754123456).")
            return render(request, 'storefront/checkout.html', {
                'store': store,
                'cart': cart,
                'gateway_live': gateway_live,
            })
        customer_phone = normalized_phone

        cart_items = list(cart)
        price_changes = []
        for item in cart_items:
            current_price = item['product'].final_price
            if item['price'] != current_price:
                cart.cart[str(item['product'].id)]['price'] = str(current_price)
                price_changes.append(item['product'].name)
        if price_changes:
            cart.save()
            cart_items = list(cart)
            messages.info(
                request,
                "Bei ya bidhaa zifuatazo imebadilishwa: " + ", ".join(price_changes) +
                ". Jumla imehesabiwa kwa bei mpya.",
            )

        shortages = [
            f"'{item['name']}' (unahitaji {item['quantity']}, zilizobaki {item['product'].stock})"
            for item in cart_items
            if not item['product'].is_active or item['quantity'] > item['product'].stock
        ]
        if shortages:
            messages.error(
                request,
                "Bidhaa hizi hazitoshi stoo: " + "; ".join(shortages) +
                ". Punguza idadi kwenye kapu au chagua bidhaa nyingine.",
            )
            return redirect('storefront:checkout', slug=store.slug)

        if delivery_district and delivery_district not in delivery_address:
            saved_address = f"{delivery_district}, {delivery_address}" if delivery_address else delivery_district
        else:
            saved_address = delivery_address

        # Create Order
        total_amount = cart.get_total_price()
        order = Order.objects.create(
            store=store,
            customer_name=customer_name,
            customer_phone=customer_phone,
            delivery_region=delivery_region,
            delivery_address=saved_address,
            total_amount=total_amount,
            payment_method=payment_method,
            notes=notes,
        )

        # Create Order Items
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                product_name=item['name'],
                unit_price=item['price'],
                quantity=item['quantity'],
                subtotal=item['total_price'],
            )

        # If mobile money automated payment selected, initiate gateway push
        mobile_network = request.POST.get('mobile_network', 'mpesa').strip()
        pay_res = {}
        if payment_method == 'mobile_money' and gateway_live:
            gateway = get_payment_gateway()
            pay_res = gateway.initiate_payment(order, customer_phone, network=mobile_network)
            if pay_res.get('reference'):
                order.payment_reference = pay_res.get('reference')
            if pay_res.get('status') == 'paid':
                order.save(update_fields=['payment_reference'])
                order, _ = confirm_order_payment(order.pk)
                messages.success(
                    request,
                    pay_res.get('message') or f"Malipo ya oda #{order.order_number} yamefanikiwa!",
                )
            elif pay_res.get('reference'):
                order.payment_status = 'pending_verification'
                order.save(update_fields=['payment_reference', 'payment_status'])
            elif pay_res.get('message'):
                messages.warning(request, pay_res['message'])

        # Clear cart
        cart.clear()

        # Remember which orders belong to this browser, so only the buyer
        # can trigger payment verification for them.
        owned_orders = request.session.get('my_order_numbers', [])
        owned_orders.append(order.order_number)
        request.session['my_order_numbers'] = owned_orders[-20:]

        # Redirect to Order Confirmation
        request.session['latest_pay_res'] = pay_res
        if pay_res.get('checkout_url'):
            # Kadi: mteja anapelekwa kwenye ukurasa salama wa WisoPay.
            return redirect(pay_res['checkout_url'])
        return redirect('storefront:order_success', slug=store.slug, order_number=order.order_number)

    return render(request, 'storefront/checkout.html', {
        'store': store,
        'cart': cart,
        'gateway_live': gateway_live,
    })

def verify_payment_view(request, slug, order_number):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)

    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST required'}, status=405)

    # Oda inaweza kuthibitishwa tu na browser iliyoifanya checkout.
    if order_number not in request.session.get('my_order_numbers', []):
        return JsonResponse({
            'status': 'error',
            'message': 'Oda hii haijulikani kwenye kifaa hiki.',
        }, status=403)

    order = get_object_or_404(Order, store=store, order_number=order_number)

    if order.payment_status == 'paid':
        return JsonResponse({
            'status': 'paid',
            'order_number': order.order_number,
            'delivery_otp': order.delivery_otp,
            'message': 'Malipo yamethibitishwa!',
        })

    if not payment_gateway_is_live():
        return JsonResponse({
            'status': 'pending',
            'order_number': order.order_number,
            'message': 'Malipo yanasubiri uthibitisho wa mfumo (Admin).',
        })

    gateway = get_payment_gateway()
    res = gateway.verify_payment(order.payment_reference)

    if res.get('status') == 'paid':
        order, _ = confirm_order_payment(order.pk)
        return JsonResponse({
            'status': 'paid',
            'order_number': order.order_number,
            'delivery_otp': order.delivery_otp,
            'message': 'Malipo yamethibitishwa kikamilifu!',
        })

    return JsonResponse({'status': 'pending', 'order_number': order.order_number, 'message': 'Malipo yanasubiri uthibitisho.'})

@require_POST
def confirm_receipt_view(request, slug, order_number):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)

    if order_number not in request.session.get('my_order_numbers', []):
        messages.info(request, "Thibitisha namba yako ya simu kwanza ili kuthibitisha oda hii.")
        return redirect('storefront:track_order', slug=store.slug)

    order = get_object_or_404(Order, store=store, order_number=order_number)
    from apps.orders.services import confirm_order_receipt

    try:
        confirm_order_receipt(order.pk)
    except ValueError as exc:
        messages.warning(request, str(exc))
    else:
        messages.success(request, "Asante! Umethibitisha kuwa umepokea mzigo wako.")
    return redirect('storefront:order_success', slug=store.slug, order_number=order.order_number)


def order_success_view(request, slug, order_number):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    request.seo = {'robots': 'noindex, nofollow'}

    if order_number not in request.session.get('my_order_numbers', []):
        messages.info(request, "Thibitisha namba yako ya simu ili kuona oda hii.")
        return redirect('storefront:track_order', slug=store.slug)

    order = get_object_or_404(Order, store=store, order_number=order_number)

    pay_res = request.session.pop('latest_pay_res', None)
    whatsapp_link = generate_whatsapp_order_link(order)

    context = {
        'store': store,
        'order': order,
        'pay_res': pay_res,
        'whatsapp_link': whatsapp_link,
    }
    return render(request, 'storefront/order_success.html', context)

def track_order_view(request, slug):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    request.seo = {
        'title': f'Fuatilia Oda - {store.name}',
        'robots': 'noindex, nofollow',
    }

    order = None
    error = ''
    if request.method == 'POST':
        order_number = request.POST.get('order_number', '').strip().upper()
        phone = request.POST.get('phone', '').strip()

        if not order_number or not normalize_tz_phone(phone):
            error = "Weka namba ya oda na namba sahihi ya simu."
        else:
            order = (
                store.orders.filter(order_number__iexact=order_number)
                .prefetch_related('items')
                .first()
            )
            if order and phones_match(order.customer_phone, phone):
                owned = request.session.get('my_order_numbers', [])
                if order.order_number not in owned:
                    owned.append(order.order_number)
                    request.session['my_order_numbers'] = owned[-20:]
            else:
                order = None
                error = "Oda haijapatikana. Hakikisha namba ya oda na simu ni sahihi."

    return render(request, 'storefront/order_track.html', {
        'store': store,
        'order': order,
        'error': error,
        'whatsapp_link': generate_whatsapp_order_link(order) if order else None,
    })


def tanzania_regions_api(request):
    """
    Returns the authoritative list of 31 Tanzania administrative regions and their districts.
    """
    from .tanzania_data import TANZANIA_REGIONS
    return JsonResponse({
        'status': 'success',
        'country': 'Tanzania',
        'total_regions': len(TANZANIA_REGIONS),
        'regions': TANZANIA_REGIONS
    })
