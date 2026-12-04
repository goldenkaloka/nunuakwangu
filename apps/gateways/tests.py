import hashlib
import hmac
import json
from decimal import Decimal
from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings

from apps.gateways.payments import MalipoPayGateway, WisoPayGateway, payment_gateway_is_live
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

    def test_retries_after_timeout_and_uses_generous_timeout(self):
        response = mock.Mock(status_code=200, text='{"successful": true, "request_id": 7}')
        response.json.return_value = {'successful': True, 'request_id': 7}

        with mock.patch(
            'apps.gateways.sms.requests.post',
            side_effect=[requests.exceptions.Timeout('slow'), response],
        ) as post, mock.patch('apps.gateways.sms.time.sleep'):
            result = self._gateway().send_sms('0712345678', 'Habari')

        self.assertEqual(result['status'], 'success')
        self.assertEqual(post.call_count, 2)
        self.assertEqual(post.call_args.kwargs['timeout'], 30)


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


WISOPAY_WEBHOOK_URL = '/api/gateways/wisopay/webhook/'
WISOPAY_SECRET = 'whsec_test_secret'


@override_settings(
    PAYMENT_GATEWAY_PROVIDER='wisopay',
    WISOPAY_API_KEY='dpay_test_abc123',
    WISOPAY_BASE_URL='https://api.wisopay.io',
)
class WisoPayGatewayTests(TestCase):
    """WisoPay: payload, idempotency, status mapping na usalama wa payout."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_wisopay',
            password='password123',
            phone_number='0712222222',
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la WisoPay',
            slug='duka-la-wisopay',
            whatsapp_number='255712222222',
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa WisoPay',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=Decimal('40000.00'),
            payment_method='mobile_money',
        )

    @staticmethod
    def _response(status_code=201, payload=None):
        response = mock.Mock(status_code=status_code)
        response.content = b'{}'
        response.json.return_value = payload or {}
        return response

    def test_initiate_payment_sends_expected_request(self):
        payload = {'id': 'TXN-TEST-1', 'status': 'PROCESSING', 'checkoutUrl': None}

        with mock.patch(
            'apps.gateways.payments.requests.post',
            return_value=self._response(201, payload),
        ) as post:
            result = WisoPayGateway().initiate_payment(self.order, '0712345678')

        body = post.call_args.kwargs['json']
        headers = post.call_args.kwargs['headers']
        self.assertEqual(body['amount_minor'], 40000)
        self.assertEqual(body['currency'], 'TZS')
        self.assertEqual(body['merchant_reference'], self.order.order_number)
        self.assertEqual(body['phone_number'], '255712345678')
        self.assertEqual(headers['Authorization'], 'Bearer dpay_test_abc123')
        self.assertEqual(headers['Idempotency-Key'], f'order-{self.order.order_number}')
        self.assertTrue(post.call_args.args[0].endswith('/v1/payments'))
        self.assertEqual(result['status'], 'pending_push')
        self.assertEqual(result['reference'], 'TXN-TEST-1')

    def test_completed_payment_reports_paid(self):
        payload = {'id': 'TXN-TEST-2', 'status': 'COMPLETED'}

        with mock.patch(
            'apps.gateways.payments.requests.post',
            return_value=self._response(201, payload),
        ):
            result = WisoPayGateway().initiate_payment(self.order, '0712345678')

        self.assertEqual(result['status'], 'paid')
        self.assertEqual(result['reference'], 'TXN-TEST-2')

    def test_api_error_reports_failed_with_message(self):
        payload = {'error': {'type': 'validation_error', 'message': 'amount_minor must be at least 200'}}

        with mock.patch(
            'apps.gateways.payments.requests.post',
            return_value=self._response(400, payload),
        ):
            result = WisoPayGateway().initiate_payment(self.order, '0712345678')

        self.assertEqual(result['status'], 'failed')
        self.assertIn('amount_minor', result['message'])

    def test_verify_payment_maps_provider_status(self):
        cases = {
            'COMPLETED': 'paid',
            'PROCESSING': 'pending',
            'CREATED': 'pending',
            'FAILED': 'failed',
            'TIMEOUT': 'failed',
        }
        for provider_status, expected in cases.items():
            with self.subTest(provider_status=provider_status):
                with mock.patch(
                    'apps.gateways.payments.requests.get',
                    return_value=self._response(200, {'id': 'TXN-1', 'status': provider_status}),
                ):
                    result = WisoPayGateway().verify_payment('TXN-1')
                self.assertEqual(result['status'], expected)

    def test_network_error_never_reports_paid(self):
        import requests as requests_lib

        with mock.patch(
            'apps.gateways.payments.requests.get',
            side_effect=requests_lib.RequestException('boom'),
        ):
            result = WisoPayGateway().verify_payment('TXN-1')

        self.assertNotEqual(result['status'], 'paid')
        self.assertEqual(result['status'], 'pending')

    def test_missing_key_never_reports_paid(self):
        with override_settings(WISOPAY_API_KEY=''):
            self.assertFalse(payment_gateway_is_live())
            self.assertEqual(WisoPayGateway().verify_payment('TXN-1')['status'], 'pending')

    def test_payout_skips_non_phone_accounts(self):
        from apps.orders.models import Payout

        payout = Payout.objects.create(
            store=self.store,
            gross_amount=Decimal('40000.00'),
            platform_fee=Decimal('600.00'),
            net_amount=Decimal('39400.00'),
            channel='Lipa Namba',
            account_number='550011',
            recipient_name=self.store.name,
        )

        with mock.patch('apps.gateways.payments.requests.post') as post:
            result = WisoPayGateway().disburse_payout(payout)

        post.assert_not_called()
        self.assertEqual(result['status'], 'pending')

    def test_payout_sends_mobile_payload(self):
        from apps.orders.models import Payout

        payout = Payout.objects.create(
            store=self.store,
            gross_amount=Decimal('40000.00'),
            platform_fee=Decimal('600.00'),
            net_amount=Decimal('39400.00'),
            channel='M-Pesa',
            account_number='0712345678',
            recipient_name='Juma Mollel',
        )

        with mock.patch(
            'apps.gateways.payments.requests.post',
            return_value=self._response(201, {'id': 'po_1', 'status': 'PROCESSING'}),
        ) as post:
            result = WisoPayGateway().disburse_payout(payout)

        body = post.call_args.kwargs['json']
        self.assertEqual(body['amount_minor'], 39400)
        self.assertEqual(body['channel'], 'mobile')
        self.assertEqual(body['phone_number'], '255712345678')
        self.assertEqual(post.call_args.kwargs['headers']['Idempotency-Key'], f'payout-{payout.payout_reference}')
        self.assertEqual(result['status'], 'processing')


@override_settings(
    PAYMENT_GATEWAY_PROVIDER='wisopay',
    WISOPAY_API_KEY='',
    WISOPAY_WEBHOOK_SECRET=WISOPAY_SECRET,
)
class WisoPayWebhookTests(TestCase):
    """Webhook ya WisoPay: sahihi, kiasi, na kutokurudia mkopo wa pochi."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_wisopay_wh',
            password='password123',
            phone_number='0713333333',
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la WisoPay Webhook',
            slug='duka-la-wisopay-wh',
            whatsapp_number='255713333333',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya WisoPay',
            price=20000,
            stock=10,
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa WisoPay Webhook',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=Decimal('40000.00'),
            payment_method='mobile_money',
            payment_status='pending_verification',
            payment_reference='TXN-WH-1',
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
            'id': 'TXN-WH-1',
            'status': 'COMPLETED',
            'amount_minor': '40000',
            'currency': 'TZS',
            'merchant_reference': self.order.order_number,
        }
        data.update(overrides)
        return {
            'event': 'payment.completed',
            'data': data,
            'timestamp': '2026-11-25T08:14:31.552Z',
        }

    def post_signed(self, payload, secret=WISOPAY_SECRET):
        body = json.dumps(payload).encode('utf-8')
        signature = hmac.new(secret.encode('utf-8'), body, hashlib.sha256).hexdigest()
        return self.client.post(
            WISOPAY_WEBHOOK_URL,
            data=body,
            content_type='application/json',
            HTTP_X_WISOPAY_SIGNATURE=signature,
        )

    def wallet_balance(self):
        wallet = Wallet.objects.filter(store=self.store).first()
        return wallet.pending_balance if wallet else Decimal('0.00')

    def test_missing_signature_is_rejected(self):
        response = self.client.post(
            WISOPAY_WEBHOOK_URL,
            data=json.dumps(self.payload()),
            content_type='application/json',
        )

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(self.order.payment_status, 'paid')

    def test_unconfigured_secret_fails_closed(self):
        with override_settings(WISOPAY_WEBHOOK_SECRET=''):
            response = self.post_signed(self.payload(), secret='')

        self.assertEqual(response.status_code, 403)

    def test_valid_signature_confirms_order(self):
        response = self.post_signed(self.payload())

        self.order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.wallet_balance(), Decimal('39400.00'))
        self.assertEqual(self.product.stock, 8)

    def test_duplicate_event_does_not_double_credit(self):
        self.post_signed(self.payload())
        self.post_signed(self.payload())

        self.order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.wallet_balance(), Decimal('39400.00'))
        self.assertEqual(self.product.stock, 8)

    def test_amount_mismatch_is_ignored(self):
        response = self.post_signed(self.payload(amount_minor='1000'))

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.wallet_balance(), Decimal('0.00'))

    def test_other_events_are_acknowledged(self):
        response = self.post_signed({'event': 'payment.failed', 'data': {'id': 'TXN-WH-1'}})

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(self.order.payment_status, 'paid')

    def test_payout_event_updates_status(self):
        from apps.orders.models import Payout

        payout = Payout.objects.create(
            store=self.store,
            gross_amount=Decimal('40000.00'),
            platform_fee=Decimal('600.00'),
            net_amount=Decimal('39400.00'),
            channel='M-Pesa',
            account_number='0712345678',
            recipient_name=self.store.name,
            status='processing',
        )

        response = self.post_signed({
            'event': 'payout.completed',
            'data': {'id': 'po_1', 'reference': payout.payout_reference, 'status': 'COMPLETED'},
        })

        payout.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payout.status, 'completed')
