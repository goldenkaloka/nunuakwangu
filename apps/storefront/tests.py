from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase, override_settings
from django.urls import resolve

from apps.orders.cart import Cart
from apps.orders.models import Order
from apps.products.models import Category, Product
from apps.storefront.views import (
    checkout_view,
    order_success_view,
    product_detail_view,
    store_home_view,
    track_order_view,
)
from apps.stores.models import Store

User = get_user_model()


class CheckoutPaymentTests(TestCase):
    """Malipo ya kiotomatiki yanaonekana tu ikiwa gateway halisi imeunganishwa."""

    def setUp(self):
        self.factory = RequestFactory()
        owner = User.objects.create_user(
            username='muuzaji_malipo',
            password='password123',
            phone_number='0744444444',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Malipo',
            slug='duka-la-malipo',
            whatsapp_number='255744444444',
            lipa_namba_type='M-Pesa Till',
            lipa_namba_number='111222',
            lipa_namba_name='DUKA LA MALIPO',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Jaribio',
            price=10000,
            stock=5,
        )

    def make_request(self, data=None):
        if data is None:
            request = self.factory.get('/checkout/')
        else:
            request = self.factory.post('/checkout/', data)
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        Cart(request, self.store.id).add(self.product)
        return request

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_checkout_shows_gateway_payment_and_otp_notice(self):
        response = checkout_view(self.make_request(), slug=self.store.slug)
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Malipo Salama (Payment Gateway)', html)
        self.assertIn('OTP', html)
        self.assertNotIn('Lipa Moja kwa Moja', html)

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_checkout_always_uses_mobile_money_gateway(self):
        request = self.make_request({
            'customer_name': 'Mteja wa Jaribio',
            'customer_phone': '0712345678',
            'delivery_address': 'Sinza Mori, Dar es Salaam',
            'mobile_network': 'mpesa',
        })

        response = checkout_view(request, slug=self.store.slug)

        self.assertEqual(response.status_code, 302)
        order = Order.objects.latest('id')
        self.assertEqual(order.payment_method, 'mobile_money')
        self.assertEqual(order.payment_status, 'unpaid')

    @override_settings(PAYMENT_GATEWAY_PROVIDER='mock')
    def test_mock_gateway_marks_every_checkout_paid(self):
        """Mock mode is for demos: a checkout must complete successfully."""
        request = self.make_request({
            'customer_name': 'Mteja wa Mock',
            'customer_phone': '0712345678',
            'delivery_address': 'Sinza Mori, Dar es Salaam',
            'mobile_network': 'mpesa',
        })

        response = checkout_view(request, slug=self.store.slug)

        self.assertEqual(response.status_code, 302)
        order = Order.objects.latest('id')
        self.assertEqual(order.payment_status, 'paid')
        self.assertEqual(order.status, 'confirmed')
        self.assertTrue(order.payment_reference.startswith('TZPAY-'))

    def test_mobile_pay_button_submits_the_main_checkout_form(self):
        """The sticky mobile button must post the filled form, not an empty one."""
        response = checkout_view(self.make_request(), slug=self.store.slug)
        html = response.content.decode('utf-8')

        self.assertIn('id="checkoutForm"', html)
        self.assertIn('form="checkoutForm"', html)
        self.assertNotIn('main-checkout-form', html)

    def test_checkout_shows_loading_state_on_pay(self):
        response = checkout_view(self.make_request(), slug=self.store.slug)
        html = response.content.decode('utf-8')

        self.assertIn('data-checkout-submit', html)
        self.assertIn('data-submit-spinner', html)
        self.assertIn('Tunakamilisha malipo', html)


class PlainStoreUrlTests(TestCase):
    """Store links use plain /store/<slug>/ URLs; old /@<slug>/ links redirect permanently."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_url',
            password='password123',
            phone_number='0755555555',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la URL',
            slug='duka-la-url',
            whatsapp_number='255755555555',
        )

    def test_store_absolute_url_is_plain(self):
        self.assertEqual(self.store.get_absolute_url(), '/store/duka-la-url/')

    def test_legacy_store_url_redirects_to_plain_url(self):
        response = self.client.get('/@duka-la-url/')

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], '/store/duka-la-url/')

    def test_legacy_product_url_redirects_to_plain_url(self):
        response = self.client.get('/@duka-la-url/p/bidhaa/')

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], '/store/duka-la-url/p/bidhaa/')

    def test_legacy_redirect_keeps_query_string(self):
        response = self.client.get('/@duka-la-url/?cat=viatu')

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], '/store/duka-la-url/?cat=viatu')

    def test_plain_store_url_resolves(self):
        match = resolve('/store/duka-la-url/')

        self.assertEqual(match.view_name, 'storefront:store_home')


class StockEnforcementTests(TestCase):
    """Mteja hawezi kuweka kapuni au kulipa bidhaa zaidi ya stoo iliyopo."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_stoo',
            password='password123',
            phone_number='0722222222',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Stoo',
            slug='duka-la-stoo',
            whatsapp_number='255722222222',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Kiatu cha Stoo',
            price=10000,
            stock=3,
        )
        self.add_url = f'/store/{self.store.slug}/cart/add/{self.product.id}/?ajax=1'

    def add(self, quantity=1):
        return self.client.post(
            self.add_url,
            {'quantity': quantity},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

    def checkout(self):
        return self.client.post(f'/store/{self.store.slug}/checkout/', {
            'customer_name': 'Mteja wa Stoo',
            'customer_phone': '0712345678',
            'delivery_region': 'Dar es Salaam',
            'delivery_district': 'Kinondoni',
            'delivery_address': 'Mbezi Beach',
            'payment_method': 'lipa_namba',
        })

    def test_add_to_cart_is_capped_by_stock(self):
        response = self.add(5)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['cart_count'], 3)
        self.assertIn('stoo', response.json()['message'])

    def test_sold_out_product_cannot_be_added(self):
        self.product.stock = 0
        self.product.save()

        response = self.add()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['status'], 'error')

    def test_cart_cannot_exceed_stock_on_repeat_adds(self):
        self.add(3)

        response = self.add()

        self.assertEqual(response.status_code, 400)

    def test_checkout_rejects_when_stock_dropped(self):
        self.add(2)
        self.product.stock = 1
        self.product.save()

        response = self.checkout()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].endswith('/checkout/'))
        self.assertEqual(Order.objects.count(), 0)


@override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
class PaymentVerificationAccessTests(TestCase):
    """Uthibitisho wa malipo unafanywa tu na browser iliyoagiza."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_verify',
            password='password123',
            phone_number='0733333333',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Uthibitisho',
            slug='duka-la-uthibitisho',
            whatsapp_number='255733333333',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Uthibitisho',
            price=10000,
            stock=2,
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa Uthibitisho',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=Decimal('10000.00'),
            payment_method='lipa_namba',
            payment_status='pending_verification',
        )
        self.verify_url = (
            f'/store/{self.store.slug}/order/{self.order.order_number}/verify-payment/'
        )

    def test_get_is_rejected(self):
        self.assertEqual(self.client.get(self.verify_url).status_code, 405)

    def test_order_not_owned_by_browser_is_rejected(self):
        self.assertEqual(self.client.post(self.verify_url).status_code, 403)

    def test_buyer_can_verify_own_order(self):
        self.client.post(
            f'/store/{self.store.slug}/cart/add/{self.product.id}/?ajax=1',
            {'quantity': 1},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.client.post(f'/store/{self.store.slug}/checkout/', {
            'customer_name': 'Mteja wa Uthibitisho',
            'customer_phone': '0712345678',
            'delivery_address': 'Kariakoo',
            'payment_method': 'lipa_namba',
        })
        order = Order.objects.latest('id')
        url = f'/store/{self.store.slug}/order/{order.order_number}/verify-payment/'

        response = self.client.post(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'pending')


class CheckoutValidationTests(TestCase):
    """Checkout inakagua namba ya simu na bei mpya kabla ya kuunda oda."""

    def setUp(self):
        self.factory = RequestFactory()
        owner = User.objects.create_user(
            username='muuzaji_checkout',
            password='password123',
            phone_number='0788888888',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Checkout',
            slug='duka-la-checkout',
            whatsapp_number='255788888888',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Checkout',
            price=10000,
            stock=5,
        )
        self.add_url = f'/store/{self.store.slug}/cart/add/{self.product.id}/?ajax=1'
        self.checkout_url = f'/store/{self.store.slug}/checkout/'

    def payload(self, **overrides):
        data = {
            'customer_name': 'Mteja wa Checkout',
            'customer_phone': '0712345678',
            'delivery_region': 'Dar es Salaam',
            'delivery_address': 'Kariakoo',
            'payment_method': 'lipa_namba',
        }
        data.update(overrides)
        return data

    def build_request(self, data=None):
        request = self.factory.post(self.checkout_url, data or self.payload())
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        Cart(request, self.store.id).add(self.product)
        return request

    def test_invalid_phone_is_rejected(self):
        response = checkout_view(
            self.build_request(self.payload(customer_phone='12345')),
            slug=self.store.slug,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_uses_current_price(self):
        request = self.build_request()
        self.product.price = 12000
        self.product.save(update_fields=['price'])

        response = checkout_view(request, slug=self.store.slug)

        self.assertEqual(response.status_code, 302)
        order = Order.objects.latest('id')
        self.assertEqual(order.total_amount, Decimal('12000.00'))

    def test_phone_is_stored_in_canonical_format(self):
        response = checkout_view(
            self.build_request(self.payload(customer_phone='+255 712 345 678')),
            slug=self.store.slug,
        )

        self.assertEqual(response.status_code, 302)
        order = Order.objects.latest('id')
        self.assertEqual(order.customer_phone, '255712345678')


class OrderTrackingTests(TestCase):
    """Mteja anafuatilia oda kwa namba ya oda + simu; ukurasa wa mafanikio umefungwa."""

    def setUp(self):
        self.factory = RequestFactory()
        owner = User.objects.create_user(
            username='muuzaji_track',
            password='password123',
            phone_number='0799999999',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Ufuatiliaji',
            slug='duka-la-ufuatiliaji',
            whatsapp_number='255799999999',
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa Ufuatiliaji',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=Decimal('10000.00'),
            payment_method='lipa_namba',
            payment_status='unpaid',
        )
        self.track_url = f'/store/{self.store.slug}/track/'
        self.success_url = f'/store/{self.store.slug}/order/{self.order.order_number}/'

    def build_request(self, method, url, data=None):
        request = self.factory.post(url, data) if method == 'POST' else self.factory.get(url)
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        return request

    def test_track_with_matching_phone_shows_order(self):
        request = self.build_request('POST', self.track_url, {
            'order_number': self.order.order_number,
            'phone': '0712345678',
        })

        response = track_order_view(request, slug=self.store.slug)

        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')
        self.assertIn('Kuletewa: Dar es Salaam, Kariakoo', html)
        self.assertNotIn('Oda haijapatikana', html)

    def test_track_with_wrong_phone_hides_order(self):
        request = self.build_request('POST', self.track_url, {
            'order_number': self.order.order_number,
            'phone': '0700000000',
        })

        response = track_order_view(request, slug=self.store.slug)

        self.assertEqual(response.status_code, 200)
        self.assertIn('Oda haijapatikana', response.content.decode('utf-8'))

    def test_success_page_requires_verified_order(self):
        request = self.build_request('GET', self.success_url)

        response = order_success_view(request, slug=self.store.slug, order_number=self.order.order_number)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].endswith(f'/store/{self.store.slug}/track/'))

    def test_success_page_visible_after_tracking(self):
        request = self.build_request('GET', self.success_url)
        request.session['my_order_numbers'] = [self.order.order_number]

        response = order_success_view(request, slug=self.store.slug, order_number=self.order.order_number)

        self.assertEqual(response.status_code, 200)


class StoreExperienceRenderingTests(TestCase):
    """Duka linaweza kuonyesha Classic au Brand bila kubadilisha data yake."""

    def setUp(self):
        self.factory = RequestFactory()
        owner = User.objects.create_user(
            username='muuzaji_experience',
            password='password123',
            phone_number='0700000001',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Muonekano',
            slug='duka-la-muonekano',
            whatsapp_number='255700000001',
            bio='Hadithi ya duka letu.',
            experience='classic',
        )
        Category.objects.create(store=self.store, name='Viatu')
        self.product = Product.objects.create(
            store=self.store,
            name='Kiatu Teule',
            price=25000,
            stock=3,
            is_featured=True,
            is_active=True,
        )

    def render_home(self, query=''):
        request = self.factory.get(f'/store/{self.store.slug}/{query}')
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        return store_home_view(request, slug=self.store.slug)

    def render_product(self):
        request = self.factory.get(f'/store/{self.store.slug}/p/{self.product.slug}/')
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        return product_detail_view(request, slug=self.store.slug, product_slug=self.product.slug)

    def test_new_store_defaults_to_classic(self):
        self.assertEqual(Store._meta.get_field('experience').default, 'classic')

    def test_classic_renders_classic_layout(self):
        response = self.render_home()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Nunua Salama', html)
        self.assertIn('Bidhaa teule', html)
        self.assertIn('Kiatu Teule', html)
        self.assertNotIn('@duka-la-muonekano', html)

    def test_brand_renders_editorial_sections(self):
        self.store.experience = 'brand'
        self.store.save(update_fields=['experience'])

        response = self.render_home()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Nunua Salama', html)
        self.assertIn('Bidhaa teule', html)
        self.assertIn('Unahitaji msaada?', html)
        self.assertIn('Kiatu Teule', html)
        self.assertNotIn('Hadithi ya Duka', html)
        self.assertNotIn('Kwa nini nunua', html)
        self.assertNotIn('@duka-la-muonekano', html)

    def test_unknown_experience_falls_back_to_classic(self):
        self.store.experience = 'haipo'
        self.store.save(update_fields=['experience'])

        response = self.render_home()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Nunua Salama', html)
        self.assertIn('Bidhaa teule', html)

    def test_brand_without_featured_products_still_renders(self):
        self.store.experience = 'brand'
        self.store.save(update_fields=['experience'])
        self.product.is_featured = False
        self.product.save(update_fields=['is_featured'])

        response = self.render_home()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Bidhaa teule', html)
        self.assertIn('Unahitaji msaada?', html)
        self.assertIn('Kiatu Teule', html)

    def test_brand_search_hides_editorial_sections(self):
        self.store.experience = 'brand'
        self.store.save(update_fields=['experience'])

        response = self.render_home('?q=Kiatu')
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('&ldquo;Kiatu&rdquo;', html)
        self.assertNotIn('Bidhaa teule', html)
        self.assertNotIn('Hadithi ya Duka', html)
        self.assertNotIn('Unahitaji msaada?', html)
        self.assertIn('Kiatu Teule', html)

    def test_brand_product_page_uses_brand_chrome(self):
        self.store.experience = 'brand'
        self.store.save(update_fields=['experience'])

        response = self.render_product()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('font-family: -apple-system', html)
        self.assertIn('Nunua sasa', html)
        self.assertIn('Uliza kuhusu bidhaa hii', html)
        self.assertNotIn('Fungua Duka Lako', html)
        self.assertNotIn('Rudi Dukani', html)

    def test_classic_product_page_keeps_classic_chrome(self):
        response = self.render_product()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Nunua sasa', html)
        self.assertIn('Uliza kuhusu bidhaa hii', html)
