import json
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils.datastructures import MultiValueDict
from PIL import Image as PILImage

from apps.dashboard.forms import MAX_GALLERY_IMAGES
from apps.dashboard.views import (
    appearance_preview_view,
    appearance_view,
    categories_list_view,
    category_delete_view,
    offline_view,
    order_detail_view,
    overview_view,
    product_create_view,
    product_edit_view,
    subscription_view,
)
from apps.orders.models import Order, OrderItem
from apps.products.models import Category, Product, ProductImage
from apps.storefront.views import product_detail_view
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
        self.assertEqual(data['theme_color'], '#073b35')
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

    def test_unpaid_order_hides_seller_direct_confirm_action(self):
        html = self.render_detail().content.decode('utf-8')

        self.assertNotIn('Nimeipokea', html)
        self.assertNotIn('987654', html)

    def test_paid_order_hides_confirm_action(self):
        self.order.payment_status = 'paid'
        self.order.save()

        html = self.render_detail().content.decode('utf-8')

        self.assertNotIn('Nimeipokea', html)


class CategoryAndGalleryTests(TestCase):
    """Muuzaji anaweza kuunda kategoria zake na kudhibiti picha nyingi za bidhaa."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='muuzaji_kategoria',
            password='password123',
            phone_number='0766666666',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=self.user,
            name='Duka la Kategoria',
            slug='duka-la-kategoria',
            whatsapp_number='255766666666',
        )
        self.storage_override = override_settings(STORAGES={
            'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
            'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
        })
        self.storage_override.enable()

    def tearDown(self):
        self.storage_override.disable()

    def make_image(self, name='picha.png'):
        buffer = BytesIO()
        PILImage.new('RGB', (12, 12), (30, 40, 50)).save(buffer, format='PNG')
        return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

    def make_request(self, path, data, files=None):
        request = self.factory.post(path, data)
        request.user = self.user
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        # Parse the urlencoded body first (upload handlers cannot be set later),
        # then inject the multipart files for the multiple-image field.
        request._load_post_and_files()
        if files:
            request._files = MultiValueDict(files)
        return request

    def base_product_data(self, **overrides):
        data = {
            'name': 'Viatu vya Ngozi',
            'price': '45000',
            'stock': '4',
            'category': '',
            'new_category': '',
            'description': '',
            'display_order': '999',
        }
        data.update(overrides)
        return data

    def test_seller_can_create_own_category_from_product_form(self):
        request = self.make_request(
            '/dashboard/products/add/',
            self.base_product_data(new_category='Viatu vya Wanawake'),
            files={'main_image': [self.make_image()]},
        )

        response = product_create_view(request)

        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(store=self.store)
        self.assertEqual(product.category.name, 'Viatu vya Wanawake')

    def test_category_page_adds_and_rejects_duplicates(self):
        create_request = self.make_request('/dashboard/categories/', {'name': 'Nguo'})
        categories_list_view(create_request)

        duplicate_request = self.make_request('/dashboard/categories/', {'name': 'nguo'})
        response = categories_list_view(duplicate_request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.store.categories.count(), 1)
        self.assertIn('tayari ipo', response.content.decode('utf-8'))

    def test_deleting_category_keeps_products(self):
        category = Category.objects.create(store=self.store, name='Simu')
        product = Product.objects.create(
            store=self.store,
            category=category,
            name='Simu ya Mkononi',
            price=300000,
            stock=1,
        )

        request = self.make_request(f'/dashboard/categories/{category.pk}/delete/', {})
        category_delete_view(request, pk=category.pk)

        product.refresh_from_db()
        self.assertIsNone(product.category)
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_create_product_with_multiple_gallery_images(self):
        request = self.make_request(
            '/dashboard/products/add/',
            self.base_product_data(),
            files={
                'main_image': [self.make_image('kuu.png')],
                'gallery_images': [self.make_image('picha1.png'), self.make_image('picha2.png')],
            },
        )

        response = product_create_view(request)

        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(store=self.store)
        self.assertEqual(product.gallery_images.count(), 2)

    def test_edit_removes_and_adds_gallery_images(self):
        product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Picha',
            price=10000,
            stock=2,
            main_image=self.make_image('kuu.png'),
        )
        first = ProductImage.objects.create(product=product, image=self.make_image('a.png'))
        kept = ProductImage.objects.create(product=product, image=self.make_image('b.png'))

        request = self.make_request(
            f'/dashboard/products/{product.pk}/edit/',
            {**self.base_product_data(name='Bidhaa ya Picha'), 'remove_gallery': [str(first.pk)]},
            files={'gallery_images': [self.make_image('c.png')]},
        )

        response = product_edit_view(request, pk=product.pk)

        self.assertEqual(response.status_code, 302)
        remaining = list(product.gallery_images.values_list('id', flat=True))
        self.assertNotIn(first.pk, remaining)
        self.assertIn(kept.pk, remaining)
        self.assertEqual(len(remaining), 2)

    def test_gallery_limit_is_enforced(self):
        product = Product.objects.create(
            store=self.store,
            name='Bidhaa Iliyojaa Picha',
            price=10000,
            stock=1,
            main_image=self.make_image('kuu.png'),
        )
        for index in range(MAX_GALLERY_IMAGES):
            ProductImage.objects.create(product=product, image=self.make_image(f'{index}.png'))

        request = self.make_request(
            f'/dashboard/products/{product.pk}/edit/',
            self.base_product_data(name='Bidhaa Iliyojaa Picha'),
            files={'gallery_images': [self.make_image('ziada.png')]},
        )

        response = product_edit_view(request, pk=product.pk)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(product.gallery_images.count(), MAX_GALLERY_IMAGES)
        self.assertIn('picha za ziada hadi', response.content.decode('utf-8'))


class ProductDetailGalleryTests(TestCase):
    """Ukurasa wa bidhaa unabadilisha picha kuu mteja anapobonyeza picha ndogo."""

    def setUp(self):
        self.storage_override = override_settings(STORAGES={
            'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
            'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
        })
        self.storage_override.enable()
        user = User.objects.create_user(
            username='muuzaji_picha',
            password='password123',
            phone_number='0788888888',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=user,
            name='Duka la Picha Nyingi',
            slug='duka-la-picha-nyingi',
            whatsapp_number='255788888888',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa ya Picha Nyingi',
            price=20000,
            stock=3,
            main_image=self.make_image('kuu.png'),
        )
        ProductImage.objects.create(product=self.product, image=self.make_image('nyingine.png'))

    def tearDown(self):
        self.storage_override.disable()

    def make_image(self, name):
        buffer = BytesIO()
        PILImage.new('RGB', (12, 12), (10, 120, 60)).save(buffer, format='PNG')
        return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

    def test_thumbnails_switch_active_image(self):
        request = RequestFactory().get(f'/store/{self.store.slug}/p/{self.product.slug}/')
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()

        response = product_detail_view(request, slug=self.store.slug, product_slug=self.product.slug)
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('activeImage', html)
        self.assertIn(self.product.main_image.url, html)
        self.assertIn(self.product.gallery_images.first().image.url, html)


class StoreAppearanceTests(TestCase):
    """Muonekano wa duka: kuchagua, kubadilisha na kuonyesha kabla ya kuhifadhi."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='muuzaji_muonekano',
            password='password123',
            phone_number='0711111111',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=self.user,
            name='Duka la Muonekano',
            slug='duka-la-muonekano',
            whatsapp_number='255711111111',
            bio='Hadithi ya duka letu.',
        )
        self.product = Product.objects.create(
            store=self.store,
            name='Bidhaa Teule',
            price=15000,
            stock=4,
            is_featured=True,
        )

    def build_request(self, data=None):
        request = (
            self.factory.post(reverse('dashboard:appearance'), data)
            if data is not None
            else self.factory.get(reverse('dashboard:appearance'))
        )
        request.user = self.user
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()
        MessageMiddleware(lambda r: None).process_request(request)
        return request

    def test_appearance_page_lists_both_experiences(self):
        response = appearance_view(self.build_request())
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Classic', content)
        self.assertIn('Brand', content)
        self.assertIn('Tazama kwa bidhaa zako', content)
        self.assertIn(reverse('dashboard:appearance_preview', args=['classic']), content)
        self.assertIn(reverse('dashboard:appearance_preview', args=['brand']), content)

    def test_switch_to_brand_saves_choice(self):
        response = appearance_view(self.build_request({'experience': 'brand'}))

        self.assertEqual(response.status_code, 302)
        self.store.refresh_from_db()
        self.assertEqual(self.store.experience, 'brand')

    def test_invalid_choice_is_rejected(self):
        self.store.experience = 'classic'
        self.store.save(update_fields=['experience'])

        response = appearance_view(self.build_request({'experience': 'haipo'}))

        self.assertEqual(response.status_code, 200)
        self.store.refresh_from_db()
        self.assertEqual(self.store.experience, 'classic')

    def test_switching_keeps_products_and_orders(self):
        appearance_view(self.build_request({'experience': 'brand'}))
        appearance_view(self.build_request({'experience': 'classic'}))

        self.store.refresh_from_db()
        self.assertEqual(self.store.experience, 'classic')
        self.assertEqual(self.store.products.count(), 1)
        self.assertEqual(self.store.products.first().name, 'Bidhaa Teule')

    def test_preview_shows_choice_without_saving(self):
        request = self.build_request()
        response = appearance_preview_view(request, 'brand')
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Onyesho la Brand', html)
        self.assertIn('Bidhaa teule', html)
        self.store.refresh_from_db()
        self.assertEqual(self.store.experience, 'classic')

    def test_preview_rejects_unknown_experience(self):
        with self.assertRaises(Http404):
            appearance_preview_view(self.build_request(), 'haipo')

    def test_preview_requires_login(self):
        response = self.client.get(
            reverse('dashboard:appearance_preview', args=['brand'])
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])
