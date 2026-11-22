import hashlib
import hmac
import json
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings

from apps.gateways.payments import MalipoPayGateway, payment_gateway_is_live
from apps.orders.models import Order, OrderItem, Wallet
from apps.products.models import Product
from apps.stores.models import Store

User = get_user_model()

WEBHOOK_URL = '/api/gateways/malipopay/webhook/'
WEBHOOK_SECRET = 'test-webhook-secret'


@override_settings(MALIPOPAY_WEBHOOK_SECRET=WEBHOOK_SECRET)
class WebhookSecurityTests(TestCase):
    """Webhook ya malipo lazima iwe na sahihi, na isikubali callback mara mbili."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_webhook',
            password='password123',
            phone_number='0711111111',
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Webhook',
            slug='duka-la-webhook',
            whatsapp_number='255711111111',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Webhook',
            price=20000,
            stock=10,
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa Webhook',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=Decimal('40000.00'),
            payment_method='mobile_money',
            payment_status='pending_verification',
            payment_reference='MPAY-WH-123',
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name=self.product.name,
            unit_price=20000,
            quantity=2,
            subtotal=40000,
        )
        self.client = Client()

    def payload(self, **overrides):
        data = {
            'reference': self.order.order_number,
            'status': 'SUCCESS',
            'amount': 40000,
        }
        data.update(overrides)
        return {'success': True, 'event': 'payment.success', 'data': data}

    def post_signed(self, payload, secret=WEBHOOK_SECRET):
        body = json.dumps(payload).encode('utf-8')
        signature = hmac.new(secret.encode('utf-8'), body, hashlib.sha256).hexdigest()
        return self.client.post(
            WEBHOOK_URL,
            data=body,
            content_type='application/json',
            HTTP_X_MALIPOPAY_SIGNATURE=signature,
        )

    def wallet_balance(self):
        wallet = Wallet.objects.filter(store=self.store).first()
        return wallet.pending_balance if wallet else Decimal('0.00')

    def test_missing_signature_is_rejected(self):
        response = self.client.post(
            WEBHOOK_URL,
            data=json.dumps(self.payload()),
            content_type='application/json',
        )

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.wallet_balance(), Decimal('0.00'))

    def test_wrong_signature_is_rejected(self):
        body = json.dumps(self.payload()).encode('utf-8')
        response = self.client.post(
            WEBHOOK_URL,
            data=body,
            content_type='application/json',
            HTTP_X_MALIPOPAY_SIGNATURE='deadbeef',
        )

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(self.order.payment_status, 'paid')

    @override_settings(MALIPOPAY_WEBHOOK_SECRET='')
    def test_unconfigured_secret_fails_closed(self):
        response = self.post_signed(self.payload(), secret='')

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(self.order.payment_status, 'paid')

    def test_valid_signature_confirms_and_credits_once(self):
        response = self.post_signed(self.payload())

        self.order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.order.status, 'confirmed')
        self.assertEqual(self.wallet_balance(), Decimal('39400.00'))
        self.assertEqual(self.product.stock, 8)

    def test_duplicate_callback_does_not_double_credit(self):
        self.post_signed(self.payload())
        self.post_signed(self.payload())

        self.order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.wallet_balance(), Decimal('39400.00'))
        self.assertEqual(self.product.stock, 8)

    def test_amount_mismatch_is_ignored(self):
        response = self.post_signed(self.payload(amount=1000))

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.wallet_balance(), Decimal('0.00'))


class GatewaySafetyTests(TestCase):
    """Bila gateway halisi, hakuna malipo yanayopaswa kuonekana 'paid'."""

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_simulation_never_reports_paid(self):
        result = MalipoPayGateway().verify_payment('MPAY-TEST123')

        self.assertNotEqual(result['status'], 'paid')
        self.assertEqual(result['status'], 'pending')

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_gateway_is_not_live_without_token(self):
        self.assertFalse(payment_gateway_is_live())

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='live-token')
    def test_gateway_is_live_with_token(self):
        self.assertTrue(payment_gateway_is_live())


@override_settings(
    SMS_GATEWAY_PROVIDER='beem',
    BEEM_API_KEY='test-key',
    BEEM_SECRET_KEY='test-secret',
    BEEM_SENDER_ID='univshop',
    BEEM_BASE_URL='https://apisms.beem.africa',
)
class BeemSMSGatewayTests(TestCase):
    """Beem SMS: payload, phone format, and failure handling."""

    def _gateway(self):
        from apps.gateways.sms import get_sms_gateway

        return get_sms_gateway()

    def test_sends_international_payload(self):
        response = mock.Mock(status_code=200, text='{"successful": true, "request_id": 42}')
        response.json.return_value = {'successful': True, 'request_id': 42}

        with mock.patch('apps.gateways.sms.requests.post', return_value=response) as post:
            result = self._gateway().send_sms('0712345678', 'Habari')

        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['request_id'], 42)
        payload = post.call_args.kwargs['json']
        self.assertEqual(payload['source_addr'], 'univshop')
        self.assertEqual(payload['recipients'][0]['dest_addr'], '255712345678')
        self.assertEqual(post.call_args.kwargs['auth'], ('test-key', 'test-secret'))
        self.assertTrue(post.call_args.args[0].endswith('/v1/send'))

    @override_settings(BEEM_API_KEY='', BEEM_SECRET_KEY='')
    def test_missing_credentials_fails_without_request(self):
        with mock.patch('apps.gateways.sms.requests.post') as post:
            result = self._gateway().send_sms('0712345678', 'Habari')

        post.assert_not_called()
        self.assertEqual(result['status'], 'failed')

    def test_api_rejection_is_reported(self):
        response = mock.Mock(status_code=200, text='{"successful": false, "message": "bad"}')
        response.json.return_value = {'successful': False, 'message': 'Invalid sender'}

        with mock.patch('apps.gateways.sms.requests.post', return_value=response):
            result = self._gateway().send_sms('0712345678', 'Habari')

        self.assertEqual(result['status'], 'failed')
        self.assertIn('Invalid sender', result['error'])


class OperationalSMSToggleTests(TestCase):
    """Order SMS is skipped when SMS_OPERATIONAL_ENABLED is off."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_sms',
            password='password123',
            phone_number='0755550000',
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la SMS',
            slug='duka-la-sms',
            whatsapp_number='255755550000',
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa SMS',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=Decimal('10000.00'),
            payment_method='lipa_namba',
        )

    @override_settings(SMS_OPERATIONAL_ENABLED=False)
    def test_order_sms_skipped_when_disabled(self):
        from apps.events.tasks import task_send_order_created_notifications

        with mock.patch('apps.events.tasks.get_sms_gateway') as gateway:
            result = task_send_order_created_notifications(self.order.id)

        gateway.assert_not_called()
        self.assertEqual(result['status'], 'disabled')
