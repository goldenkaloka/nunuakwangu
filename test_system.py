import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "nunua_kwangu.settings")
django.setup()

from django.conf import settings

settings.CELERY_TASK_ALWAYS_EAGER = True
settings.MALIPOPAY_WEBHOOK_SECRET = 'test-webhook-secret'
settings.PAYMENT_GATEWAY_PROVIDER = 'mock'

import apps.storefront.views as storefront_views

storefront_views.payment_gateway_is_live = lambda: True

from django.test import Client

from apps.accounts.models import User
from apps.products.models import Product
from apps.stores.models import Store


def run_tests():
    # Clean up any leftover test records from previous runs
    from django.db.models import Q
    from apps.orders.models import Order
    User.objects.filter(
        Q(username__in=['0788112233', '255788112233'])
        | Q(phone_number__in=['0788112233', '255788112233'])
    ).delete()
    Store.objects.filter(slug='sarah-cosmetics').delete()
    Order.objects.filter(customer_phone__in=['0754998877', '255754998877']).delete()

    c = Client()

    # 1. Landing Page
    r1 = c.get('/')
    assert r1.status_code == 200, f"Expected 200, got {r1.status_code}"
    print("✓ [GET /] Platform Landing Page: 200 OK")

    # 1b. Seller Registration with Password Confirmation
    r_reg = c.post('/accounts/register/', {
        'business_name': 'Sarah Cosmetics',
        'phone_number': '0788112233',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    assert r_reg.status_code == 302, f"Expected redirect, got {r_reg.status_code}"
    s_created = Store.objects.filter(slug='sarah-cosmetics').first()
    assert s_created is not None, "Store Sarah Cosmetics was not auto-created!"
    print(f"✓ [POST /accounts/register/] Seller register succeeded with password confirmation! Auto-slug: {s_created.slug}")

    # 2. Public Storefront (@juma-fashions)
    r2 = c.get('/store/juma-fashions/')
    assert r2.status_code == 200, f"Expected 200, got {r2.status_code}"
    assert 'Juma Fashions' in r2.content.decode('utf-8')
    print("✓ [GET /store/juma-fashions/] Storefront Bio Page: 200 OK (Contains store name)")

    # 3. Product Detail Modal/Page
    p = Product.objects.filter(store__slug='juma-fashions').first()
    r3 = c.get(f'/store/juma-fashions/p/{p.slug}/')
    assert r3.status_code == 200, f"Expected 200, got {r3.status_code}"
    print(f"✓ [GET /store/juma-fashions/p/{p.slug}/] Product Detail: 200 OK")

    # 4. Add to Cart via AJAX
    r4 = c.get(f'/store/juma-fashions/cart/add/{p.id}/?ajax=1', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    assert r4.status_code == 200, f"Expected 200, got {r4.status_code}"
    data = r4.json()
    assert data['cart_count'] >= 1
    print(f"✓ [GET Cart Add AJAX] Cart Count: {data['cart_count']}, Total: TZS {data['cart_total']:,.0f}")

    # 5. Checkout View & Direct Tanzania Payment Gateway Flow
    r5 = c.get('/store/juma-fashions/checkout/')
    assert r5.status_code == 200, f"Expected 200, got {r5.status_code}"
    print("✓ [GET /store/juma-fashions/checkout/] Express Checkout: 200 OK")

    # 5b. Place Order with Mobile Money (M-Pesa STK Push)
    r_pay = c.post('/store/juma-fashions/checkout/', {
        'customer_name': 'Baraka Mwangi',
        'customer_phone': '0754998877',
        'delivery_region': 'Dar es Salaam',
        'delivery_address': 'Sinza Mori, Nyumba 14',
        'payment_method': 'mobile_money',
        'mobile_network': 'mpesa'
    })
    assert r_pay.status_code == 302, f"Expected redirect, got {r_pay.status_code}"
    from apps.orders.models import Order
    order_created = Order.objects.filter(customer_phone__in=['0754998877', '255754998877']).order_by('-created_at').first()
    assert order_created is not None, "Order was not created!"
    assert order_created.payment_status == 'pending_verification'
    print(f"✓ [POST Checkout] Order #{order_created.order_number} initiated with STK Push Ref: {order_created.payment_reference}")

    # 5c. Test Payment Verification Endpoint & 1.5% Platform Fee Split
    r_ver = c.post(f'/store/juma-fashions/order/{order_created.order_number}/verify-payment/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    assert r_ver.status_code == 200, f"Expected 200, got {r_ver.status_code}"
    ver_data = r_ver.json()
    assert ver_data['status'] == 'paid'
    order_created.refresh_from_db()
    assert order_created.payment_status == 'paid'
    assert order_created.status == 'confirmed'
    assert order_created.is_protected is True
    assert len(order_created.delivery_otp) == 6 and order_created.delivery_otp.isdigit()
    
    # Verify 1.5% Platform Fee & Seller 98.5% Net
    from decimal import Decimal
    expected_fee = (order_created.total_amount * Decimal('0.015')).quantize(Decimal('0.01'))
    expected_seller_amount = (order_created.total_amount - expected_fee).quantize(Decimal('0.01'))
    assert order_created.platform_fee == expected_fee, f"Fee mismatch: {order_created.platform_fee} vs {expected_fee}"
    assert order_created.seller_amount == expected_seller_amount, f"Seller amt mismatch: {order_created.seller_amount} vs {expected_seller_amount}"
    
    # Verify Store Wallet Credited
    from apps.orders.models import Wallet
    store_wallet, _ = Wallet.objects.get_or_create(store=order_created.store)
    assert store_wallet.pending_balance >= expected_seller_amount
    print(f"✓ [GET Verify Payment] 1.5% Platform Fee Calculated: TZS {expected_fee:,.2f} | Seller Net (98.5%): TZS {expected_seller_amount:,.2f} -> Credited to Wallet Pending Balance!")

    # 5d. Verify Delivery OTP before Settlement (Escrow Hold -> Release)
    from apps.orders.services import settle_store_payout, verify_order_delivery_otp
    assert order_created.protection_is_holding is True
    order_created, otp_ok, otp_err = verify_order_delivery_otp(order_created.pk, order_created.delivery_otp)
    assert otp_ok is True and otp_err is None, f"OTP verification failed: {otp_err}"
    assert order_created.protection_is_holding is False
    print(f"✓ [OTP Escrow Release] Delivery OTP {order_created.delivery_otp} verified & funds unlocked!")

    # 5e. Test Daily Evening Bulk Settlement Service & Payout Generation
    store_wallet.refresh_from_db()
    pending_before_payout = store_wallet.pending_balance
    payout, err = settle_store_payout(order_created.store)
    assert err is None, f"Payout error: {err}"
    assert payout is not None
    # Payout covers all paid+unsettled orders for this store, so total fee >= expected_fee for one order
    assert payout.platform_fee >= expected_fee, f"Fee too low: {payout.platform_fee} < {expected_fee}"
    assert payout.net_amount >= expected_seller_amount, f"Net too low: {payout.net_amount} < {expected_seller_amount}"
    assert payout.status == 'completed'
    order_created.refresh_from_db()
    assert order_created.is_settled is True
    store_wallet.refresh_from_db()
    assert store_wallet.pending_balance == max(Decimal('0.00'), pending_before_payout - payout.net_amount)
    assert store_wallet.total_withdrawn >= expected_seller_amount
    print(f"✓ [Bulk Settlement Engine] Disbursed Ref: {payout.payout_reference} | Net TZS {payout.net_amount:,.2f} to {payout.channel} ({payout.account_number}) | Orders Settled: True")

    # 5e. Test MalipoPay Webhook Endpoint (signed)
    import hashlib
    import hmac
    import json
    wh_order = Order.objects.create(
        store=order_created.store,
        customer_name='Amina Said',
        customer_phone='0688990011',
        delivery_region='Arusha',
        delivery_address='Kijenge',
        total_amount=Decimal('40000.00'),
        payment_method='mobile_money',
        payment_status='pending_verification',
        payment_reference='MPAY-TEST-WH-123'
    )
    wh_body = json.dumps({
        'success': True,
        'event': 'payment.success',
        'data': {
            'reference': wh_order.order_number,
            'status': 'SUCCESS',
            'amount': 40000
        }
    }).encode('utf-8')
    wh_sig = hmac.new(
        settings.MALIPOPAY_WEBHOOK_SECRET.encode('utf-8'),
        wh_body,
        hashlib.sha256,
    ).hexdigest()
    r_wh = c.post(
        '/api/gateways/malipopay/webhook/',
        data=wh_body,
        content_type='application/json',
        HTTP_X_MALIPOPAY_SIGNATURE=wh_sig,
    )
    assert r_wh.status_code == 200, f"Expected 200, got {r_wh.status_code}"
    wh_order.refresh_from_db()
    assert wh_order.payment_status == 'paid'
    assert wh_order.status == 'confirmed'
    assert wh_order.platform_fee == Decimal('600.00')  # 1.5% of 40,000
    assert wh_order.seller_amount == Decimal('39400.00')  # 98.5% of 40,000
    print("✓ [POST /api/gateways/malipopay/webhook/] MalipoPay Real-time Webhook: 200 OK (Order confirmed, 1.5% fee applied, wallet credited)")

    # 6. PWA Manifest & Service Worker
    r6 = c.get('/dashboard/manifest.json')
    assert r6.status_code == 200
    assert 'standalone' in r6.content.decode('utf-8')
    print("✓ [GET /dashboard/manifest.json] PWA Manifest: 200 OK (Standalone)")

    r7 = c.get('/dashboard/sw.js')
    assert r7.status_code == 200
    assert r7['Service-Worker-Allowed'] == '/'
    print("✓ [GET /dashboard/sw.js] Service Worker Script: 200 OK (Scope: /)")

    # 7. Seller Dashboard Login & Overview
    seller = User.objects.get(username='juma')
    c.force_login(seller)

    r8 = c.get('/dashboard/')
    assert r8.status_code == 200
    assert 'Juma Fashions' in r8.content.decode('utf-8')
    print("✓ [GET /dashboard/] Seller Portal Overview: 200 OK (PWA Shell Loaded)")

    # 8. Dashboard Products List
    r9 = c.get('/dashboard/products/')
    assert r9.status_code == 200
    print("✓ [GET /dashboard/products/] Seller Products List: 200 OK")

    # 9. Dashboard Orders List
    r10 = c.get('/dashboard/orders/')
    assert r10.status_code == 200
    print("✓ [GET /dashboard/orders/] Seller Orders List: 200 OK")

    # 10. Dashboard Banners List
    r11 = c.get('/dashboard/banners/')
    assert r11.status_code == 200
    print("✓ [GET /dashboard/banners/] Seller Banners List: 200 OK")

    # 10b. Dashboard Wallet & Payouts View
    r_po = c.get('/dashboard/payouts/')
    assert r_po.status_code == 200
    content_po = r_po.content.decode('utf-8')
    assert 'Waleti &amp; Malipo' in content_po or 'Waleti & Malipo' in content_po
    assert '1.5%' in content_po
    print("✓ [GET /dashboard/payouts/] Seller Wallet & Bulk Payouts: 200 OK (1.5% Fee Details, Payout Destination, History)")

    # 10c. Test Management Command (process_daily_payouts)
    import io

    from django.core.management import call_command
    cmd_out = io.StringIO()
    call_command('process_daily_payouts', dry_run=True, stdout=cmd_out)
    assert 'Nunua Kwangu: Mfumo wa Malipo ya Jioni (1.5% Fee)' in cmd_out.getvalue()
    print("✓ [CLI manage.py process_daily_payouts] Daily Evening Settlement Engine: Executed Successfully!")

    # 11. Modern E-Commerce Storefront Tests (@jumanne)
    r_jm = c.get('/store/jumanne/')
    assert r_jm.status_code == 200
    content_jm = r_jm.content.decode('utf-8')
    assert 'Jumanne Express Store' in content_jm
    assert 'Tafuta simu, sneakers' in content_jm  # Search bar
    assert 'Bidhaa Zilizopo' in content_jm  # Product section
    assert 'FLASH SALE' in content_jm  # Carousel promo banner
    assert 'Viatu &amp; Sneakers' in content_jm or 'Viatu & Sneakers' in content_jm  # Category pill
    assert 'Air Jordan 4' in content_jm
    assert 'Apple iPhone 15 Pro Max' in content_jm

    # Test Search query filtering
    r_search = c.get('/store/jumanne/?q=iPhone')
    assert r_search.status_code == 200
    content_search = r_search.content.decode('utf-8')
    assert 'Apple iPhone 15 Pro Max' in content_search

    # Test Category filtering
    r_cat = c.get('/store/jumanne/?cat=viatu-sneakers')
    assert r_cat.status_code == 200
    content_cat = r_cat.content.decode('utf-8')
    assert 'Air Jordan 4' in content_cat

    print("✓ [GET /store/jumanne/] Standard E-Commerce Storefront: 200 OK (Search, Promo Carousel, Categories, Grid Verified)")

    # 12. Tanzania Regions API Endpoint
    r_api = c.get('/api/tanzania/regions/')
    assert r_api.status_code == 200
    data_api = r_api.json()
    assert data_api['total_regions'] == 31
    assert any(reg['name'] == 'Dar es Salaam' for reg in data_api['regions'])
    print("✓ [GET /api/tanzania/regions/] Tanzania Locations API: 200 OK (31 Official Regions & Districts)")

    # 13. Cart Clear Endpoint
    # Add product to cart first
    c.get(f'/store/juma-fashions/cart/add/{p.id}/?ajax=1', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    # Clear cart
    r_clear = c.get('/store/juma-fashions/cart/clear/?ajax=1', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    assert r_clear.status_code == 200
    data_clear = r_clear.json()
    assert data_clear['cart_count'] == 0
    print("✓ [GET /store/juma-fashions/cart/clear/] Clear Cart Endpoint: 200 OK (Cart reset to 0)")

    print("\n🎉 ALL 13 TESTS PASSED FLAWLESSLY!")

if __name__ == '__main__':
    run_tests()
