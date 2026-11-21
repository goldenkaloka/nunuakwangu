from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase, override_settings

from apps.orders.cart import Cart
from apps.orders.models import Order
from apps.products.models import Product
from apps.storefront.views import checkout_view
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
    def test_push_option_hidden_without_gateway(self):
        response = checkout_view(self.make_request(), slug=self.store.slug)
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Lipa Moja kwa Moja', html)
        self.assertNotIn('Ombi la Malipo Simuni', html)

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='live-token')
    def test_push_option_shown_with_gateway(self):
        response = checkout_view(self.make_request(), slug=self.store.slug)
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Ombi la Malipo Simuni', html)

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_mobile_money_request_falls_back_to_lipa_namba(self):
        request = self.make_request({
            'customer_name': 'Mteja wa Jaribio',
            'customer_phone': '0712345678',
            'delivery_region': 'Dar es Salaam',
            'delivery_address': 'Kariakoo, Dar es Salaam',
            'payment_method': 'mobile_money',
        })

        response = checkout_view(request, slug=self.store.slug)

        self.assertEqual(response.status_code, 302)
        order = Order.objects.latest('id')
        self.assertEqual(order.payment_method, 'lipa_namba')
        self.assertEqual(order.payment_status, 'unpaid')
