import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase
from django.urls import reverse

from apps.dashboard.views import offline_view, order_detail_view, overview_view, subscription_view
from apps.orders.models import Order, OrderItem
from apps.products.models import Product
from apps.stores.models import Store

User = get_user_model()


class PaymentReminderBannerTests(TestCase):
    """Bango la ukumbusho la namba ya malipo kwenye dashboard.

    Tunatumia RequestFactory badala ya test client kwa sababu
    Django 5.1 haitumii Python 3.14 vizuri kwenye template instrumentation.
    """

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='muuzaji',
            password='password123',
            phone_number='0712345678',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=self.user,
            name='Duka la Jaribio',
            slug='duka-la-jaribio',
            whatsapp_number='255712345678',
        )

    def render_overview(self):
        request = self.factory.get(reverse('dashboard:overview'))
        request.user = self.user
        return overview_view(request)

    def test_banner_shown_when_lipa_namba_is_empty(self):
        """Muuzaji asiye na Lipa Namba anapewa ukumbusho + fallback inaelezwa."""
        response = self.render_overview()
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Bado hujaweka namba yako ya malipo', content)
        self.assertIn('Weka Namba', content)
        # Namba ya WhatsApp inayo-tumika kama fallback inaonyeshwa
        self.assertIn('255712345678', content)

    def test_banner_hidden_when_lipa_namba_is_set(self):
        """Ukishaweka Lipa Namba, bango linatoweka."""
        self.store.lipa_namba_type = 'M-Pesa Till'
        self.store.lipa_namba_number = '5432100'
        self.store.lipa_namba_name = 'DUKA LA JARIBIO'
        self.store.save()

        response = self.render_overview()
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Bado hujaweka namba yako ya malipo', content)

    def test_banner_links_to_payment_settings_anchor(self):
        """Kitufe kinapeleka kwenye sehemu ya malipo ya Mipangilio."""
        response = self.render_overview()
        content = response.content.decode('utf-8')

        self.assertIn(f'{reverse("dashboard:settings")}#lipa-namba', content)


class DonatePageTests(TestCase):
    """Ukurasa wa kuchangia (donate) — maudhui na nia ya animation."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='mchangiaji',
            password='password123',
            phone_number='0711111111',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=self.user,
            name='Duka la Mchango',
            slug='duka-la-mchango',
            whatsapp_number='255711111111',
        )

    def render_donate(self):
        request = self.factory.get(reverse('dashboard:subscription'))
        request.user = self.user
        return subscription_view(request)

    def test_donate_page_renders_minimal_form(self):
        response = self.render_donate()
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        # Neno CHANGIA limegawanywa: CHAN [moyo] GIA
        self.assertIn('<span>CHAN</span>', content)
        self.assertIn('<span>GIA</span>', content)
        self.assertIn('Nunua Kwangu', content)

    def test_donate_page_does_not_show_support_number(self):
        response = self.render_donate()
        content = response.content.decode('utf-8')

        self.assertNotIn('0616622485', content)

    def test_donate_page_links_to_malipopay(self):
        """Kitufe kikuu kinapeleka kwenye link ya MalipoPay."""
        content = self.render_donate().content.decode('utf-8')

        self.assertIn('https://app.malipopay.co.tz/pay/donatenunuakwangu', content)
        self.assertIn('Changia Sasa', content)

    def test_donate_page_respects_reduced_motion(self):
        """Animation zote zina kikomo kwa watumiaji wanaozipunguza."""
        content = self.render_donate().content.decode('utf-8')

        self.assertIn('prefers-reduced-motion', content)
        self.assertIn('dk-beat', content)
        self.assertIn('dk-up', content)

    def test_dashboard_manifest_still_rendered(self):
        """block.super ilihitaji kuhifadhi manifest ya PWA."""
        content = self.render_donate().content.decode('utf-8')

        self.assertIn('manifest.json', content)


class PwaTests(TestCase):
    """Usanidi wa PWA ya dashboard ya muuzaji."""

    def test_manifest_is_seller_scoped(self):
        response = self.client.get(reverse('dashboard:manifest'))

        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)

        self.assertEqual(data['start_url'], '/dashboard/')
        self.assertEqual(data['scope'], '/dashboard/')
        self.assertEqual(data['display'], 'standalone')
        self.assertEqual(data['theme_color'], '#FFDD00')
        self.assertEqual(data['lang'], 'sw')

        sizes = {icon['sizes'] for icon in data['icons']}
        self.assertIn('192x192', sizes)
        self.assertIn('512x512', sizes)
        self.assertTrue(any(icon['purpose'] == 'maskable' for icon in data['icons']))

    def test_service_worker_is_served_with_scope_header(self):
        response = self.client.get(reverse('dashboard:service_worker'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Service-Worker-Allowed'], '/')

        body = response.content.decode('utf-8')
        self.assertIn('nunua-seller-v2', body)
        self.assertIn('/dashboard/offline/', body)

    def test_dashboard_registers_service_worker(self):
        user = User.objects.create_user(
            username='pwa_muuzaji',
            password='password123',
            phone_number='0722222222',
            is_seller=True,
        )
        Store.objects.create(
            owner=user,
            name='Duka la PWA',
            slug='duka-la-pwa',
            whatsapp_number='255722222222',
        )
        request = RequestFactory().get(reverse('dashboard:subscription'))
        request.user = user

        content = subscription_view(request).content.decode('utf-8')

        self.assertIn('serviceWorker', content)
        self.assertIn(reverse('dashboard:service_worker'), content)

    def test_pwa_icons_exist(self):
        for name in (
            'icon-192.png',
            'icon-512.png',
            'icon-maskable-512.png',
            'icon-180.png',
        ):
            path = Path(settings.BASE_DIR) / 'static' / 'pwa' / name
            self.assertTrue(path.exists(), f'{name} haipo')

    def test_offline_page_is_self_contained(self):
        """Ukurasa wa offline usitegemee CDN — ufunguke bila mtandao."""
        request = RequestFactory().get(reverse('dashboard:offline'))
        request.user = AnonymousUser()
        response = offline_view(request)
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Huna Mtandao', content)
        self.assertNotIn('cdn.tailwindcss.com', content)

class OrderDetailPageTests(TestCase):
    """Ukurasa wa maelezo ya oda — mpangilio wa simu."""

    def setUp(self):
        self.factory = RequestFactory()
        user = User.objects.create_user(
            username='mwenye_oda',
            password='password123',
            phone_number='0755555555',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=user,
            name='Duka la Oda',
            slug='duka-la-oda',
            whatsapp_number='255755555555',
            lipa_namba_type='M-Pesa Till',
            lipa_namba_number='987654',
            lipa_namba_name='DUKA LA ODA',
        )
        product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Oda',
            price=5000,
            stock=3,
        )
        self.order = Order.objects.create(
            store=self.store,
            customer_name='Mteja wa Oda',
            customer_phone='0712345678',
            delivery_region='Dar es Salaam',
            delivery_address='Kariakoo',
            total_amount=5000,
            payment_method='lipa_namba',
        )
        OrderItem.objects.create(
            order=self.order,
            product=product,
            product_name='Bidhaa ya Oda',
            unit_price=5000,
            quantity=1,
            subtotal=5000,
        )

    def render_detail(self):
        request = self.factory.get(f'/dashboard/orders/{self.order.pk}/')
        request.user = self.store.owner
        return order_detail_view(request, pk=self.order.pk)

    def test_order_detail_renders_all_sections(self):
        response = self.render_detail()
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.order.order_number, html)
        self.assertIn('Malipo', html)
        self.assertIn('Mteja & Uwasilishaji', html)
        self.assertIn('Badili Hadhi', html)

    def test_unpaid_lipa_namba_order_shows_confirm_action(self):
        html = self.render_detail().content.decode('utf-8')

        self.assertIn('Nimeipokea', html)
        self.assertIn('987654', html)

    def test_paid_order_hides_confirm_action(self):
        self.order.payment_status = 'paid'
        self.order.save()

        html = self.render_detail().content.decode('utf-8')

        self.assertNotIn('Nimeipokea', html)
