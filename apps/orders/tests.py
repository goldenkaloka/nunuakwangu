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
