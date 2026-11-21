from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import F, Q

from apps.stores.models import Store
from apps.products.models import Product, Category
from apps.orders.models import Order, OrderItem
from apps.orders.cart import Cart
from apps.orders.utils import generate_whatsapp_order_link
from apps.gateways.payments import get_payment_gateway, payment_gateway_is_live

def store_home_view(request, slug):
    # Handle both '@slug' or bare 'slug'
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)

    # Increment views
    Store.objects.filter(id=store.id).update(views_count=F('views_count') + 1)

    banners = store.banners.filter(is_active=True)
    categories = store.categories.all()
    
    # Filter products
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

    context = {
        'store': store,
        'banners': banners,
        'categories': categories,
        'products': products,
        'selected_cat': category_slug,
        'search_query': search_query,
        'sort_option': sort_option,
        'cart': cart,
    }
    return render(request, 'storefront/store_home.html', context)

def product_detail_view(request, slug, product_slug):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    product = get_object_or_404(Product, store=store, slug=product_slug, is_active=True)

    # Increment product views
    Product.objects.filter(id=product.id).update(views_count=F('views_count') + 1)

    cart = Cart(request, store.id)
    related_products = store.products.filter(is_active=True).exclude(id=product.id)[:4]

    return render(request, 'storefront/product_detail.html', {
        'store': store,
        'product': product,
        'cart': cart,
        'related_products': related_products
    })

def cart_add_view(request, slug, product_id):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    product = get_object_or_404(Product, id=product_id, store=store)

    cart = Cart(request, store.id)
    quantity = int(request.POST.get('quantity', 1))
    cart.add(product=product, quantity=quantity)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('ajax') == '1':
        return JsonResponse({
            'status': 'success',
            'cart_count': len(cart),
            'cart_total': float(cart.get_total_price()),
            'message': f"'{product.name}' imeongezwa kwenye cart!"
        })

    messages.success(request, f"'{product.name}' imeongezwa kwenye cart!")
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
        payment_method = request.POST.get('payment_method', 'lipa_namba')
        notes = request.POST.get('notes', '').strip()

        # Bilă gateway halisi, malipo yanafanyika kwa mkono (Lipa Namba / simu)
        if payment_method == 'mobile_money' and not gateway_live:
            payment_method = 'lipa_namba'

        if not customer_name or not customer_phone or not delivery_address:
            messages.error(request, "Tafadhali jaza taarifa zote muhimu (Jina, Simu, Mahali pa kuletewa).")
            return render(request, 'storefront/checkout.html', {
                'store': store,
                'cart': cart,
                'gateway_live': gateway_live,
            })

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
        for item in cart:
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
                order.payment_status = 'pending_verification'
                order.save(update_fields=['payment_reference', 'payment_status'])

        # Clear cart
        cart.clear()

        # Redirect to Order Confirmation
        request.session['latest_pay_res'] = pay_res
        return redirect('storefront:order_success', slug=store.slug, order_number=order.order_number)

    return render(request, 'storefront/checkout.html', {
        'store': store,
        'cart': cart,
        'gateway_live': gateway_live,
    })

def verify_payment_view(request, slug, order_number):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
    order = get_object_or_404(Order, store=store, order_number=order_number)

    if order.payment_status == 'paid':
        return JsonResponse({'status': 'paid', 'order_number': order.order_number, 'message': 'Malipo yamethibitishwa!'})

    if not payment_gateway_is_live():
        return JsonResponse({
            'status': 'pending',
            'order_number': order.order_number,
            'message': 'Malipo yatathibitishwa na muuzaji baada ya kuyapokea.',
        })

    gateway = get_payment_gateway()
    res = gateway.verify_payment(order.payment_reference)

    if res.get('status') == 'paid':
        order.payment_status = 'paid'
        order.status = 'confirmed'
        order.save(update_fields=['payment_status', 'status', 'updated_at'])

        # Credit net amount (98.5%) to seller's wallet after 1.5% fee
        from apps.orders.services import credit_order_to_wallet
        credit_order_to_wallet(order)

        # Deduct inventory
        for item in order.items.all():
            if item.product:
                item.product.stock = max(0, item.product.stock - item.quantity)
                item.product.save(update_fields=['stock'])

        # Trigger notification
        try:
            from apps.events.tasks import task_send_payment_confirmed_notification
            task_send_payment_confirmed_notification.delay(order.id)
        except Exception:
            pass

        return JsonResponse({'status': 'paid', 'order_number': order.order_number, 'message': 'Malipo yamethibitishwa kikamilifu!'})

    return JsonResponse({'status': 'pending', 'order_number': order.order_number, 'message': 'Malipo yanasubiri uthibitisho.'})

def order_success_view(request, slug, order_number):
    cleaned_slug = slug.lstrip('@')
    store = get_object_or_404(Store, slug=cleaned_slug, is_active=True)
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
