from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User

from .models import FoodOrder, MenuCategory, MenuItem, Restaurant


class FoodFlowTests(TestCase):
    def setUp(self):
        self.vendor = User.objects.create_user(
            username='0766000001', phone='0766000001', password='tisian123',
            role=User.Role.VENDOR, first_name='Neema',
        )
        self.restaurant = Restaurant.objects.create(
            owner=self.vendor, name='Neema Kitchen', region='Dar es Salaam',
            address='Sinza', phone='0766000001', delivery_fee=2000,
        )
        self.category = MenuCategory.objects.create(
            restaurant=self.restaurant, name='Vyakula'
        )
        self.item = MenuItem.objects.create(
            category=self.category, name='Wali maharage', price=4500
        )

    def test_cart_checkout_creates_order(self):
        response = self.client.post(
            reverse('food:cart_add', args=[self.item.pk]), {'qty': 2}
        )
        self.assertRedirects(
            response, reverse('food:restaurant', args=[self.restaurant.slug])
        )

        response = self.client.post(reverse('food:checkout'), {
            'customer_name': 'Amina Hassan',
            'customer_phone': '0712 345 678',
            'region': 'Dar es Salaam',
            'delivery_address': 'Mikocheni B, nyumba 12',
            'lat': -6.7712,
            'lng': 39.2421,
            'notes': '',
            'payment_method': 'mpesa',
        })
        order = FoodOrder.objects.get()
        self.assertEqual(order.subtotal, 9000)
        self.assertEqual(order.delivery_fee, 2000)
        self.assertEqual(order.total, 11000)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.customer_phone, '0712345678')
        self.assertEqual(order.payment_method, FoodOrder.Payment.MPESA)
        self.assertAlmostEqual(order.lat, -6.7712)
        self.assertAlmostEqual(order.lng, 39.2421)
        self.assertRedirects(
            response, reverse('food:order_track', args=[order.token])
        )

    def test_checkout_requires_pinned_location(self):
        self.client.post(
            reverse('food:cart_add', args=[self.item.pk]), {'qty': 1}
        )
        response = self.client.post(reverse('food:checkout'), {
            'customer_name': 'Amina Hassan',
            'customer_phone': '0712 345 678',
            'region': 'Dar es Salaam',
            'delivery_address': 'Mikocheni B',
            'notes': '',
            'payment_method': 'mpesa',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tap the map to pin your delivery location.')
        self.assertFalse(FoodOrder.objects.exists())

    def test_empty_cart_redirects_to_list(self):
        response = self.client.get(reverse('food:checkout'))
        self.assertRedirects(response, reverse('food:list'))

    def test_vendor_accepts_order(self):
        order = FoodOrder.objects.create(
            restaurant=self.restaurant, customer_name='Amina',
            customer_phone='0712345678', region='Dar es Salaam',
            delivery_address='Mikocheni', subtotal=4500, delivery_fee=2000,
            total=6500,
        )
        self.client.force_login(self.vendor)
        response = self.client.post(
            reverse('vendor:update_order_status', args=[order.pk]),
            {'status': 'accepted'},
        )
        self.assertRedirects(response, reverse('vendor:order_detail', args=[order.pk]))
        order.refresh_from_db()
        self.assertEqual(order.status, FoodOrder.Status.ACCEPTED)

    def test_vendor_cannot_skip_steps(self):
        order = FoodOrder.objects.create(
            restaurant=self.restaurant, customer_name='Amina',
            customer_phone='0712345678', region='Dar es Salaam',
            delivery_address='Mikocheni', subtotal=4500, delivery_fee=2000,
            total=6500,
        )
        self.client.force_login(self.vendor)
        self.client.post(
            reverse('vendor:update_order_status', args=[order.pk]),
            {'status': 'delivered'},
        )
        order.refresh_from_db()
        self.assertEqual(order.status, FoodOrder.Status.PENDING)

    def test_customer_can_cancel_pending_order(self):
        order = FoodOrder.objects.create(
            restaurant=self.restaurant, customer_name='Amina',
            customer_phone='0712345678', region='Dar es Salaam',
            delivery_address='Mikocheni', subtotal=4500, delivery_fee=2000,
            total=6500,
        )
        self.client.post(reverse('food:order_cancel', args=[order.token]))
        order.refresh_from_db()
        self.assertEqual(order.status, FoodOrder.Status.CANCELLED)

    def test_public_pages_render(self):
        self.assertEqual(self.client.get(reverse('landing')).status_code, 200)
        self.assertEqual(self.client.get(reverse('food:list')).status_code, 200)
        self.assertEqual(
            self.client.get(
                reverse('food:restaurant', args=[self.restaurant.slug])
            ).status_code,
            200,
        )
