import io
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.contrib.auth import authenticate
from django.core.files.base import ContentFile
from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_exempt
from PIL import Image, ImageDraw, ImageFont

from apps.orders.models import Wallet
from apps.orders.services import (
    confirm_order_payment,
    payout_eligible_orders,
    payout_minimum,
    protected_held_orders,
    settle_store_payout,
    verify_order_delivery_otp,
)
from apps.products.models import Category, Product, ProductImage
from apps.storefront.experiences import is_valid_experience
from apps.stores.models import Banner

from .auth import body, fail, ok, seller_required
from .models import ApiToken

GOAL_TARGET = 5
ORDER_BUCKETS = ('mpya', 'wamelipa', 'wamepokea')
CANCELLED_BUCKET = 'zilizoghairiwa'
MAX_GALLERY_IMAGES = 6
MAX_UPLOAD_BYTES = 8 * 1024 * 1024

PAYMENT_LABELS = {
    'mobile_money': 'Malipo mtandaoni (Admin)',
    'cash_on_delivery': 'Lipia ukipokea',
    'whatsapp': 'Oda ya WhatsApp',
}
PAYMENT_STATUS_LABELS = {
    'unpaid': 'Haijalipwa',
    'pending_verification': 'Inasubiri uhakiki',
    'paid': 'Imelipwa',
    'refunded': 'Imerudishwa',
}
ORDER_STATUS_LABELS = {
    'pending': 'Inasubiri',
    'confirmed': 'Imethibitishwa',
    'shipped': 'Iko njiani',
    'delivered': 'Imewasilishwa',
    'cancelled': 'Imeghairiwa',
}


def _store_payload(store, request):
    return {
        'name': store.name,
        'slug': store.slug,
        'link': f"nunuakwangu.com/store/{store.slug}",
        'url': request.build_absolute_uri(store.get_absolute_url()),
        'whatsapp': store.whatsapp_number,
        'phone': store.phone_number,
        'location': store.location,
        'bio': store.bio,
        'instagram': store.instagram_handle,
        'tiktok': store.tiktok_handle,
        'lipa_namba_type': store.lipa_namba_type,
        'lipa_namba_number': store.lipa_namba_number,
        'lipa_namba_name': store.lipa_namba_name,
        'is_active': store.is_active,
        'is_verified': store.is_verified,
        'views': store.views_count,
        'experience': store.experience,
        'theme_color': store.theme_color,
        'logo': (
            request.build_absolute_uri(store.logo.url) if store.logo else None
        ),
    }


def _seller_payload(user):
    return {
        'first_name': user.first_name or user.username,
        'username': user.username,
    }


def _product(product, request):
    return {
        'id': product.pk,
        'name': product.name,
        'slug': product.slug,
        'share_code': product.share_code,
        'url': request.build_absolute_uri(product.get_absolute_url()),
        'short_url': request.build_absolute_uri(
            reverse('product_short_link', args=[product.share_code])
        ),
        'price': int(product.price),
        'final_price': int(product.final_price),
        'discount_price': (
            int(product.discount_price) if product.discount_price else None
        ),
        'discount_percent': product.discount_percent,
        'stock': product.stock,
        'active': product.is_active,
        'featured': product.is_featured,
        'display_order': product.display_order,
        'description': product.description,
        'category': product.category.name if product.category_id else None,
        'image': (
            request.build_absolute_uri(product.main_image.url)
            if product.main_image else None
        ),
        'gallery': [
            {
                'id': image.pk,
                'url': request.build_absolute_uri(image.image.url),
            }
            for image in product.gallery_images.all()
        ],
        'created_at': product.created_at.isoformat(),
    }


def _category(category):
    return {
        'id': category.pk,
        'name': category.name,
        'products': category.products.count(),
    }


def _banner(banner, request):
    return {
        'id': banner.pk,
        'title': banner.title,
        'subtitle': banner.subtitle,
        'image': (
            request.build_absolute_uri(banner.image.url)
            if banner.image else None
        ),
        'cta_text': banner.cta_text,
        'product_id': banner.product_id,
        'product_name': banner.product.name if banner.product_id else None,
        'is_active': banner.is_active,
        'display_order': banner.display_order,
    }


def _upload_ok(upload):
    return (
        upload is not None
        and upload.size > 0
        and upload.size <= MAX_UPLOAD_BYTES
    )


def _bucket(order):
    if order.status == 'cancelled':
        return CANCELLED_BUCKET
    if order.status == 'delivered' or order.buyer_confirmed_at:
        return 'wamepokea'
    if order.payment_status == 'paid':
        return 'wamelipa'
    return 'mpya'


def _order(order):
    items = list(order.items.all())
    if items:
        first = items[0]
        label = f"{first.product_name} × {first.quantity}"
        if len(items) > 1:
            label += f" +{len(items) - 1} nyingine"
        subtotal = sum(int(item.subtotal) for item in items)
    else:
        label = 'Bidhaa hazijatajwa'
        subtotal = int(order.total_amount)
    return {
        'id': order.pk,
        'number': order.order_number,
        'customer_name': order.customer_name,
        'customer_phone': order.customer_phone,
        'items_label': label,
        'items': [
            {
                'name': item.product_name,
                'quantity': item.quantity,
                'unit_price': int(item.unit_price),
                'subtotal': int(item.subtotal),
            }
            for item in items
        ],
        'amount': int(order.total_amount),
        'subtotal': subtotal,
        'platform_fee': int(order.platform_fee),
        'seller_amount': int(order.seller_amount),
        'status': order.status,
        'status_label': ORDER_STATUS_LABELS.get(order.status, order.status),
        'payment_status': order.payment_status,
        'payment_status_label': PAYMENT_STATUS_LABELS.get(
            order.payment_status, order.payment_status,
        ),
        'payment_method': order.payment_method,
        'payment_method_label': PAYMENT_LABELS.get(
            order.payment_method, order.payment_method,
        ),
        'bucket': _bucket(order),
        'region': order.delivery_region,
        'address': order.delivery_address,
        'notes': order.notes,
        'is_protected': order.is_protected,
        'protection_holding': order.protection_is_holding,
        'otp_required': bool(
            order.is_protected
            and order.payment_status == 'paid'
            and order.buyer_confirmed_at is None
        ),
        'otp_verified': order.buyer_confirmed_at is not None,
        'delivered_at': order.delivered_at.isoformat() if order.delivered_at else None,
        'buyer_confirmed_at': (
            order.buyer_confirmed_at.isoformat()
            if order.buyer_confirmed_at else None
        ),
        'created_at': order.created_at.isoformat(),
    }


def _payout(payout):
    return {
        'reference': payout.payout_reference,
        'amount': int(payout.net_amount),
        'channel': payout.channel,
        'status': payout.status,
        'created_at': payout.created_at.isoformat(),
    }


def _streak(store):
    today = timezone.localdate()
    days = set(
        store.orders.filter(payment_status='paid')
        .values_list('created_at__date', flat=True)
    )
    count = 0
    day = today
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count


def _placeholder_image(name):
    image = Image.new('RGB', (900, 900), '#F7F7EF')
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((70, 70, 830, 830), radius=110, fill='#E7FFC2')
    letter = (name.strip()[:1] or 'N').upper()
    try:
        font = ImageFont.truetype('arial.ttf', 380)
    except OSError:
        font = ImageFont.load_default(size=380)
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    draw.text(
        ((900 - (right - left)) / 2 - left, (900 - (bottom - top)) / 2 - top),
        letter,
        font=font,
        fill='#073B35',
    )
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=90)
    return ContentFile(
        buffer.getvalue(),
        name=f"{slugify(name)[:40] or 'bidhaa'}.jpg",
    )


def _parse_decimal(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def _category_for(data, store):
    """Inatafuta au kutengeneza kategoria kutoka `category_id` au `category_name`."""
    if data.get('category_id'):
        try:
            return Category.objects.filter(
                pk=int(data['category_id']), store=store,
            ).first(), None
        except (TypeError, ValueError):
            return None, 'Kategoria haipatikani.'
    name = ' '.join(str(data.get('category_name') or '').split())[:60]
    if not name:
        return None, None
    category = Category.objects.filter(store=store, name__iexact=name).first()
    if category is None:
        category = Category.objects.create(store=store, name=name)
    return category, None


def _apply_product_data(product, data, store):
    """Inaweka thamani zilizothibitishwa kwenye bidhaa; inarudisha kosa au None."""
    if 'name' in data or product.pk is None:
        name = str(data.get('name') or '').strip()
        if not name or len(name) > 150:
            return 'Jina la bidhaa linahitajika (herufi 150 kwa juu).'
        product.name = name

    if 'price' in data or product.pk is None:
        price = _parse_decimal(data.get('price'))
        if price is None:
            return 'Bei si sahihi.'
        if price <= 0:
            return 'Bei lazima iwe kubwa kuliko sifuri.'
        product.price = price

    if 'discount_price' in data:
        raw = data.get('discount_price')
        if raw in (None, '', 0, '0'):
            product.discount_price = None
        else:
            discount = _parse_decimal(raw)
            if discount is None or discount <= 0:
                return 'Bei ya ofa si sahihi.'
            if discount >= product.price:
                return 'Bei ya ofa lazima iwe chini ya bei halisi.'
            product.discount_price = discount
    elif product.discount_price and product.discount_price >= product.price:
        product.discount_price = None

    if 'stock' in data or product.pk is None:
        try:
            stock = int(data.get('stock', 10))
        except (TypeError, ValueError):
            return 'Idadi iliyopo si sahihi.'
        if stock < 0:
            return 'Idadi iliyopo haiwezi kuwa chini ya sifuri.'
        product.stock = stock

    if 'description' in data:
        product.description = str(data.get('description') or '').strip()[:5000]
    if 'is_active' in data:
        product.is_active = bool(data.get('is_active'))
    if 'is_featured' in data:
        product.is_featured = bool(data.get('is_featured'))
    if 'display_order' in data:
        try:
            display_order = int(data.get('display_order'))
        except (TypeError, ValueError):
            return 'Nafasi ya kuonekana si sahihi.'
        if display_order < 1:
            return 'Nafasi ya kuonekana si sahihi.'
        product.display_order = display_order

    if 'category_id' in data or 'category_name' in data or 'category' in data:
        if data.get('category_id') or data.get('category_name'):
            category, error = _category_for(data, store)
            if error:
                return error
            product.category = category
        else:
            product.category = None
    return None


@csrf_exempt
def login_view(request):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    data = body(request)
    if data is None:
        return fail('Ombi si sahihi.')
    phone = str(data.get('phone') or '').strip()
    password = str(data.get('password') or '')
    if not phone or not password:
        return fail('Weka namba ya simu na nenosiri.')

    user = authenticate(request, username=phone, password=password)
    if user is None or not user.is_active:
        return fail('Namba ya simu au nenosiri si sahihi.', 401, 'bad_credentials')

    store = getattr(user, 'store', None)
    if store is None:
        return fail(
            'Account hii haina duka bado. Kamilisha usajili kwenye tovuti.',
            409,
            'store_missing',
        )

    token = ApiToken.issue(user)
    return ok({
        'token': token.key,
        'seller': _seller_payload(user),
        'store': _store_payload(store, request),
    })


@csrf_exempt
@seller_required
def logout_view(request):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    request.api_token.delete()
    return ok({'ok': True})


@seller_required
def overview_view(request):
    store = request.store
    today = timezone.localdate()
    paid_orders = store.orders.filter(payment_status='paid')
    paid_today = paid_orders.filter(created_at__date=today)
    sales_today = paid_today.aggregate(total=Sum('total_amount'))['total'] or 0
    total_sales = paid_orders.aggregate(total=Sum('total_amount'))['total'] or 0
    held_total = sum(
        (order.seller_amount for order in protected_held_orders(store)),
        Decimal('0.00'),
    )
    week_start = today - timedelta(days=6)
    daily = (
        paid_orders.filter(created_at__date__gte=week_start)
        .annotate(day=TruncDate('created_at', tzinfo=timezone.get_current_timezone()))
        .values('day')
        .annotate(total=Sum('total_amount'))
    )
    by_day = {row['day']: int(row['total'] or 0) for row in daily}
    sales_trend = [
        {
            'day': (week_start + timedelta(days=offset)).isoformat(),
            'total': by_day.get(week_start + timedelta(days=offset), 0),
        }
        for offset in range(7)
    ]
    wallet, _ = Wallet.objects.get_or_create(store=store)
    return ok({
        'seller': _seller_payload(request.user),
        'store': _store_payload(store, request),
        'stats': {
            'sales_today': int(sales_today),
            'total_sales': int(total_sales),
            'total_orders': store.orders.count(),
            'new_orders': store.orders.filter(status__in=('pending', 'confirmed')).count(),
            'goal_done': paid_today.count(),
            'goal_target': GOAL_TARGET,
            'streak_days': _streak(store),
            'protected_total': int(held_total),
            'wallet_pending': int(wallet.pending_balance),
            'products_count': store.products.count(),
            'active_products': store.products.filter(is_active=True).count(),
            'views_count': store.views_count,
            'sales_trend': sales_trend,
        },
    })


@csrf_exempt
@seller_required
def products_view(request):
    store = request.store
    if request.method == 'GET':
        products = store.products.select_related('category').all()
        return ok({
            'products': [_product(p, request) for p in products],
            'categories': [_category(c) for c in store.categories.all()],
        })
    if request.method != 'POST':
        return fail('Method not allowed.', 405)

    data = body(request)
    if data is None:
        return fail('Ombi si sahihi.')

    product = Product(store=store)
    error = _apply_product_data(product, data, store)
    if error:
        return fail(error)

    product.main_image.save(
        f"{slugify(product.name)[:40] or 'bidhaa'}.jpg",
        _placeholder_image(product.name),
        save=False,
    )
    product.save()
    return ok({'product': _product(product, request)}, status=201)


@csrf_exempt
@seller_required
def product_detail_view(request, pk):
    product = request.store.products.select_related('category').filter(pk=pk).first()
    if product is None:
        return fail('Bidhaa haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    data = body(request)
    if data is None:
        return fail('Ombi si sahihi.')
    error = _apply_product_data(product, data, request.store)
    if error:
        return fail(error)
    product.save()
    return ok({'product': _product(product, request)})


@csrf_exempt
@seller_required
def product_delete_view(request, pk):
    product = request.store.products.filter(pk=pk).first()
    if product is None:
        return fail('Bidhaa haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    product.delete()
    return ok({'ok': True})


@csrf_exempt
@seller_required
def product_image_view(request, pk):
    product = request.store.products.filter(pk=pk).first()
    if product is None:
        return fail('Bidhaa haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    upload = request.FILES.get('image')
    if upload is None:
        return fail('Chagua picha ya bidhaa.')
    if upload.size > MAX_UPLOAD_BYTES:
        return fail('Picha ni kubwa mno. Tumia picha chini ya 8MB.')
    product.main_image = upload
    product.save()
    return ok({'product': _product(product, request)})


@csrf_exempt
@seller_required
def product_gallery_view(request, pk):
    product = request.store.products.filter(pk=pk).first()
    if product is None:
        return fail('Bidhaa haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    uploads = request.FILES.getlist('images') or request.FILES.getlist('image')
    if not uploads:
        return fail('Chagua picha angalau moja.')
    for upload in uploads:
        if not _upload_ok(upload):
            return fail('Picha moja ni kubwa mno. Tumia picha chini ya 8MB.')
    existing = product.gallery_images.count()
    if existing + len(uploads) > MAX_GALLERY_IMAGES:
        return fail(
            f'Bidhaa moja inaweza kuwa na picha za ziada hadi '
            f'{MAX_GALLERY_IMAGES}. Futa picha zisizohitajika kwanza.'
        )
    for upload in uploads:
        ProductImage.objects.create(product=product, image=upload)
    return ok({'product': _product(product, request)})


@csrf_exempt
@seller_required
def product_gallery_delete_view(request, pk, image_id):
    product = request.store.products.filter(pk=pk).first()
    if product is None:
        return fail('Bidhaa haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    image = product.gallery_images.filter(pk=image_id).first()
    if image is None:
        return fail('Picha haipatikani.', 404)
    image.delete()
    return ok({'product': _product(product, request)})


@csrf_exempt
@seller_required
def categories_view(request):
    store = request.store
    if request.method == 'GET':
        return ok({'categories': [_category(c) for c in store.categories.all()]})
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    data = body(request)
    if data is None:
        return fail('Ombi si sahihi.')
    name = ' '.join(str(data.get('name') or '').split())
    if not name:
        return fail('Weka jina la kategoria.')
    if len(name) > 60:
        return fail('Jina la kategoria ni refu mno (herufi 60 kwa juu).')
    if store.categories.filter(name__iexact=name).exists():
        return fail('Kategoria hii tayari ipo kwenye duka lako.')
    category = Category.objects.create(store=store, name=name)
    return ok({'category': _category(category)}, status=201)


@csrf_exempt
@seller_required
def category_delete_view(request, pk):
    category = request.store.categories.filter(pk=pk).first()
    if category is None:
        return fail('Kategoria haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    category.delete()
    return ok({'ok': True})


@csrf_exempt
@seller_required
def banners_view(request):
    store = request.store
    if request.method == 'GET':
        return ok({
            'banners': [
                _banner(banner, request)
                for banner in store.banners.select_related('product').all()
            ],
        })
    if request.method != 'POST':
        return fail('Method not allowed.', 405)

    title = ' '.join(str(request.POST.get('title') or '').split())
    if not title or len(title) > 100:
        return fail('Weka kichwa cha bango (herufi 100 kwa juu).')
    subtitle = str(request.POST.get('subtitle') or '').strip()[:200]
    cta_text = (
        str(request.POST.get('cta_text') or '').strip()[:50] or 'Nunua Sasa'
    )
    upload = request.FILES.get('image')
    if upload is None:
        return fail('Chagua picha ya bango.')
    if upload.size > MAX_UPLOAD_BYTES:
        return fail('Picha ni kubwa mno. Tumia picha chini ya 8MB.')

    product = None
    raw_product = request.POST.get('product_id')
    if raw_product:
        product = store.products.filter(pk=raw_product).first()
        if product is None:
            return fail('Bidhaa iliyochaguliwa haipatikani.')

    try:
        display_order = int(request.POST.get('display_order') or 0)
    except (TypeError, ValueError):
        return fail('Mpangilio wa bango si sahihi.')
    if display_order < 0:
        return fail('Mpangilio wa bango si sahihi.')

    raw_active = str(request.POST.get('is_active') or '1').lower()
    banner = Banner.objects.create(
        store=store,
        title=title,
        subtitle=subtitle,
        image=upload,
        product=product,
        cta_text=cta_text,
        is_active=raw_active not in ('0', 'false', 'no', 'off'),
        display_order=display_order,
    )
    return ok({'banner': _banner(banner, request)}, status=201)


@csrf_exempt
@seller_required
def banner_delete_view(request, pk):
    banner = request.store.banners.filter(pk=pk).first()
    if banner is None:
        return fail('Bango haipatikani.', 404)
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    banner.delete()
    return ok({'ok': True})


@seller_required
def orders_view(request):
    orders = list(
        request.store.orders.prefetch_related('items')
    )
    tab = request.GET.get('tab', '')
    if tab in ORDER_BUCKETS:
        orders = [
            order for order in orders
            if order.status != 'cancelled'
            and order.payment_status != 'refunded'
            and _bucket(order) == tab
        ]
    elif tab == CANCELLED_BUCKET:
        orders = [
            order for order in orders
            if order.status == 'cancelled'
        ]
    else:
        orders = [
            order for order in orders
            if order.payment_status != 'refunded'
        ]
    orders.sort(key=lambda order: order.created_at, reverse=True)
    return ok({
        'orders': [_order(order) for order in orders],
    })


def _seller_order(request, pk):
    return request.store.orders.prefetch_related('items').filter(pk=pk).first()


@csrf_exempt
@seller_required
def deliver_view(request, pk):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    order = _seller_order(request, pk)
    if order is None:
        return fail('Oda haipatikani.', 404)
    if order.status in ('cancelled', 'delivered'):
        return fail('Oda hii haiwezi kubadilishwa.', 409)
    order.status = 'delivered'
    order.save(update_fields=['status', 'delivered_at', 'updated_at'])
    return ok({'order': _order(order)})


@csrf_exempt
@seller_required
def verify_otp_view(request, pk):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    order = _seller_order(request, pk)
    if order is None:
        return fail('Oda haipatikani.', 404)
    data = body(request)
    if data is None:
        return fail('Ombi si sahihi.')
    otp = str(data.get('otp') or '').strip()
    if not otp:
        return fail('Weka namba ya OTP uliyopewa na mteja.')
    order, verified, error = verify_order_delivery_otp(order.pk, otp)
    if not verified:
        return fail(error or 'OTP si sahihi.')
    return ok({'order': _order(order)})


@csrf_exempt
@seller_required
def mark_paid_view(request, pk):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    return fail(
        'Malipo yote yanapitia mfumo wa Admin/Gateway na kuthibitishwa moja kwa moja.',
        403,
    )


@csrf_exempt
@seller_required
def cancel_order_view(request, pk):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    order = _seller_order(request, pk)
    if order is None:
        return fail('Oda haipatikani.', 404)
    if order.payment_status == 'paid':
        return fail(
            'Oda iliyolipwa haiwezi kughairiwa. Wasiliana na Nunua Kwangu.',
            409,
        )
    if order.status != 'cancelled':
        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated_at'])
    return ok({'order': _order(order)})


@seller_required
def money_view(request):
    store = request.store
    wallet, _ = Wallet.objects.get_or_create(store=store)
    held_orders = list(protected_held_orders(store))
    held_total = sum(
        (order.seller_amount for order in held_orders),
        Decimal('0.00'),
    )
    unsettled = payout_eligible_orders(store)
    unsettled_total = sum(
        (order.seller_amount for order in unsettled),
        Decimal('0.00'),
    )
    minimum_payout = payout_minimum()
    return ok({
        'held_total': int(held_total),
        'held_count': len(held_orders),
        'wallet_pending': int(wallet.pending_balance),
        'total_withdrawn': int(wallet.total_withdrawn),
        'min_payout': int(minimum_payout),
        'can_withdraw': unsettled_total >= minimum_payout,
        'unsettled_total': int(unsettled_total),
        'unsettled_count': unsettled.count(),
        'payouts': [_payout(p) for p in store.payouts.all()[:20]],
    })


@csrf_exempt
@seller_required
def withdraw_view(request):
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    payout, error = settle_store_payout(request.store)
    if error:
        return fail(error, 409, 'nothing_to_pay')
    return ok({
        'payout': _payout(payout),
        'message': (
            f"TZS {int(payout.net_amount):,} imetumwa kwenye "
            f"{payout.channel} ({payout.account_number})."
        ),
    })


@csrf_exempt
@seller_required
def store_view(request):
    store = request.store
    if request.method == 'GET':
        return ok({'store': _store_payload(store, request)})
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    data = body(request)
    if data is None:
        return fail('Ombi si sahihi.')

    if 'name' in data:
        name = str(data.get('name') or '').strip()
        if not name or len(name) > 100:
            return fail('Jina la duka linahitajika (herufi 100 kwa juu).')
        store.name = name

    if 'whatsapp_number' in data or 'whatsapp' in data:
        raw = str(data.get('whatsapp_number') or data.get('whatsapp') or '')
        digits = ''.join(char for char in raw if char.isdigit())
        if not digits:
            return fail('Weka namba ya WhatsApp sahihi.')
        store.whatsapp_number = digits

    if 'phone_number' in data or 'phone' in data:
        phone = str(data.get('phone_number') or data.get('phone') or '').strip()
        if len(phone) > 20:
            return fail('Namba ya simu ni ndefu mno.')
        store.phone_number = phone

    if 'location' in data:
        location = str(data.get('location') or '').strip()
        if len(location) > 150:
            return fail('Mahali pa duka ni refu mno.')
        store.location = location

    if 'bio' in data:
        store.bio = str(data.get('bio') or '').strip()

    if 'instagram' in data:
        instagram = str(data.get('instagram') or '').strip()
        if len(instagram) > 60:
            return fail('Instagram handle ni ndefu mno.')
        store.instagram_handle = instagram

    if 'tiktok' in data:
        tiktok = str(data.get('tiktok') or '').strip()
        if len(tiktok) > 60:
            return fail('TikTok handle ni ndefu mno.')
        store.tiktok_handle = tiktok

    if 'slug' in data:
        slug = slugify(str(data.get('slug') or ''))[:60]
        if not slug:
            return fail('Weka link ya duka (herufi na namba tu).')
        taken = (
            store.__class__.objects
            .exclude(pk=store.pk)
            .filter(slug=slug)
            .exists()
        )
        if taken:
            return fail('Link hii inatumiwa na duka lingine. Chagua nyingine.')
        store.slug = slug

    if 'theme_color' in data:
        color = str(data.get('theme_color') or '').strip()
        if color and not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
            return fail('Rangi ya duka iwe kama #0F172A.')
        if color:
            store.theme_color = color

    if 'experience' in data:
        key = str(data.get('experience') or '').strip()
        if not is_valid_experience(key):
            return fail('Muonekano huo wa duka haupatikani.')
        store.experience = key

    for key, field, limit in (
        ('lipa_namba_type', 'lipa_namba_type', 50),
        ('lipa_namba_number', 'lipa_namba_number', 50),
        ('lipa_namba_name', 'lipa_namba_name', 100),
    ):
        if key in data:
            value = str(data.get(key) or '').strip()
            if len(value) > limit:
                return fail('Taarifa za Lipa Namba ni ndefu mno.')
            setattr(store, field, value)

    store.save()
    return ok({'store': _store_payload(store, request)})


@csrf_exempt
@seller_required
def store_logo_view(request):
    store = request.store
    if request.method != 'POST':
        return fail('Method not allowed.', 405)
    upload = request.FILES.get('logo')
    if upload is None:
        return fail('Chagua picha ya nembo.')
    if upload.size > MAX_UPLOAD_BYTES:
        return fail('Picha ni kubwa mno. Tumia picha chini ya 8MB.')
    store.logo = upload
    store.save()
    return ok({'store': _store_payload(store, request)})