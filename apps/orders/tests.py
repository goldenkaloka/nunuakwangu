from urllib.parse import unquote

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.orders.models import Order, OrderItem
from apps.orders.utils import _whatsapp_number, generate_whatsapp_order_link
from apps.products.models import Product
from apps.stores.models import Store

User = get_user_model()


class WhatsAppOrderLinkTests(TestCase):
    """Ujumbe wa WhatsApp kwa muuzaji — usahihi na namba sahihi."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_wa',
            password='password123',
            phone_number='0766666666',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la WhatsApp',
            slug='duka-la-whatsapp',
            whatsapp_number='0766666666',
            lipa_namba_type='M-Pesa Till',
            lipa_namba_number='445566',
            lipa_namba_name='DUKA LA WHATSAPP',
        )
        product = Product.objects.create(
            store=self.store,
            name='Kiatu cha Ngozi',
            price=25000,
            stock=4,
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa WhatsApp',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=25000,
            payment_method='lipa_namba',
        )
        OrderItem.objects.create(
            order=self.order,
            product=product,
            product_name='Kiatu cha Ngozi',
            unit_price=25000,
            quantity=1,
            subtotal=25000,
        )

    def message_text(self):
        link = generate_whatsapp_order_link(self.order)
        return unquote(link.split('text=', 1)[1])

    def test_phone_number_is_normalized_for_whatsapp(self):
        self.assertEqual(_whatsapp_number('0766666666'), '255766666666')
        self.assertEqual(_whatsapp_number('+255 766 666 666'), '255766666666')

        link = generate_whatsapp_order_link(self.order)
        self.assertTrue(link.startswith('https://wa.me/255766666666?text='))

    def test_unpaid_order_does_not_claim_payment_was_made(self):
        message = self.message_text()

        self.assertIn('Nitalipa', message)
        self.assertNotIn('Nimelipia', message)
        self.assertIn(self.order.order_number, message)
        self.assertIn('TZS 25,000', message)
        self.assertIn('445566', message)

    def test_paid_order_confirms_payment_in_message(self):
        self.order.payment_status = 'paid'
        self.order.save()

        message = self.message_text()

        self.assertIn('Nimelipia', message)
        self.assertIn(self.order.order_number, message)

    def test_no_whatsapp_number_returns_none(self):
        self.store.whatsapp_number = ''
        self.store.save()

        self.assertIsNone(generate_whatsapp_order_link(self.order))


class NunuaSalamaProtectionTests(TestCase):
    """Malipo ya Nunua Salama: kushikiliwa, uthibitisho na refund."""

    def setUp(self):
        owner = User.objects.create_user(
            username='muuzaji_salama',
            password='password123',
            phone_number='0755555555',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Salama',
            slug='duka-la-salama',
            whatsapp_number='0755555555',
            lipa_namba_type='M-Pesa Till',
            lipa_namba_number='778899',
            lipa_namba_name='DUKA LA SALAMA',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Shati',
            price=40000,
            stock=10,
        )

    def make_order(self, payment_method='mobile_money', total=40000):
        from apps.orders.models import OrderItem
        order = Order.objects.create(
            store=self.store,
            customer_name='Mteja Salama',
            customer_phone='0711222333',
            delivery_region='Dar es Salaam',
            delivery_address='Kinondoni',
            total_amount=total,
            payment_method=payment_method,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name='Shati',
            unit_price=total,
            quantity=1,
            subtotal=total,
        )
        return order

    def pay(self, order):
        from apps.orders.services import confirm_order_payment
        return confirm_order_payment(order.pk)[0]

    def settle(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        from apps.orders.services import settle_store_payout

        with patch('apps.gateways.payments.get_payment_gateway', return_value=SimpleNamespace()):
            return settle_store_payout(self.store)

    def test_gateway_payment_is_protected_and_held(self):
        order = self.pay(self.make_order())

        self.assertTrue(order.is_protected)
        self.assertTrue(order.protection_is_holding)

        payout, err = self.settle()

        order.refresh_from_db()
        self.assertIsNone(payout)
        self.assertIn('zilizolindwa', err)
        self.assertFalse(order.is_settled)

    def test_buyer_confirmation_releases_payout(self):
        from apps.orders.services import confirm_order_receipt

        order = self.pay(self.make_order())
        order.status = 'delivered'
        order.save()

        confirm_order_receipt(order.pk)
        order.refresh_from_db()
        self.assertIsNotNone(order.buyer_confirmed_at)

        payout, err = self.settle()
        order.refresh_from_db()
        self.assertIsNone(err)
        self.assertIsNotNone(payout)
        self.assertTrue(order.is_settled)

    def test_auto_release_after_48_hours(self):
        from datetime import timedelta

        from django.utils import timezone
        from apps.orders.services import verify_order_delivery_otp

        order = self.pay(self.make_order())
        order.status = 'delivered'
        order.save()
        order.delivered_at = timezone.now() - timedelta(hours=49)
        order.save(update_fields=['delivered_at'])

        # Bila OTP, malipo yaendelee kushikiliwa hata baada ya saa 48
        payout, err = self.settle()
        order.refresh_from_db()
        self.assertIsNone(payout)
        self.assertIsNotNone(err)
        self.assertFalse(order.is_settled)

        # Baada ya muuzaji kuingiza OTP sahihi, malipo yafunguliwe
        order, ok, otp_err = verify_order_delivery_otp(order.pk, order.delivery_otp)
        self.assertTrue(ok)
        self.assertIsNone(otp_err)

        payout, err = self.settle()
        order.refresh_from_db()
        self.assertIsNone(err)
        self.assertIsNotNone(payout)
        self.assertTrue(order.is_settled)

    def test_refund_reverses_seller_balance(self):
        from apps.orders.models import Wallet
        from apps.orders.services import refund_protected_order

        order = self.pay(self.make_order())
        wallet = Wallet.objects.get(store=self.store)
        self.assertGreater(wallet.pending_balance, 0)

        refund_protected_order(order.pk, reason='Mzigo haukufika')
        order.refresh_from_db()
        wallet.refresh_from_db()

        self.assertEqual(order.payment_status, 'refunded')
        self.assertTrue(order.is_settled)
        self.assertEqual(wallet.pending_balance, 0)
        self.assertIn('[REFUND]', order.notes)

    def test_all_paid_orders_are_protected_with_otp(self):
        order = self.pay(self.make_order(payment_method='mobile_money'))
        self.assertTrue(order.is_protected)
        self.assertTrue(order.delivery_otp)

        payout, err = self.settle()
        self.assertIsNone(payout)
        self.assertIsNotNone(err)

    def test_failed_payout_reopens_orders_and_balance(self):
        from apps.orders.models import Wallet
        from apps.orders.services import confirm_order_receipt, fail_store_payout

        order = self.pay(self.make_order())
        order.status = 'delivered'
        order.save()
        confirm_order_receipt(order.pk)

        payout, err = self.settle()
        self.assertIsNone(err)

        wallet = Wallet.objects.get(store=self.store)
        balance_after_settle = wallet.pending_balance

        fail_store_payout(payout, reason='mtandao umekataa')

        order.refresh_from_db()
        payout.refresh_from_db()
        wallet.refresh_from_db()

        self.assertEqual(payout.status, 'failed')
        self.assertFalse(order.is_settled)
        self.assertGreater(wallet.pending_balance, balance_after_settle)
        self.assertEqual(wallet.total_withdrawn, 0)

    def test_payout_requires_minimum_balance(self):
        from apps.orders.services import confirm_order_receipt

        order = self.pay(self.make_order(total=20000))
        order.status = 'delivered'
        order.save()
        confirm_order_receipt(order.pk)

        payout, err = self.settle()
        order.refresh_from_db()

        self.assertIsNone(payout)
        self.assertIn('30,000', err)
        self.assertFalse(order.is_settled)

    def test_buyer_can_confirm_receipt_from_tracking_session(self):
        from django.urls import reverse

        order = self.pay(self.make_order())
        order.status = 'delivered'
        order.save()

        session = self.client.session
        session['my_order_numbers'] = [order.order_number]
        session.save()

        response = self.client.post(
            reverse('storefront:confirm_receipt', args=[self.store.slug, order.order_number])
        )

        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertIsNotNone(order.buyer_confirmed_at)

    def test_account_without_session_cannot_confirm_receipt(self):
        from django.urls import reverse

        order = self.pay(self.make_order())
        order.status = 'delivered'
        order.save()

        response = self.client.post(
            reverse('storefront:confirm_receipt', args=[self.store.slug, order.order_number])
        )

        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertIsNone(order.buyer_confirmed_at)
