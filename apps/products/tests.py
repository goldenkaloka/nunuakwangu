from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.middleware import SessionMiddleware
from django.core.files.storage import InMemoryStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from PIL import Image as PILImage

from apps.products.models import Product
from apps.storefront.views import store_home_view
from apps.stores.models import Store

User = get_user_model()


class ProductOrderingTests(TestCase):
    """Muuzaji anapanga bidhaa zipi zionekane kwanza kwenye duka."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='mpanga',
            password='password123',
            phone_number='0733333333',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=self.user,
            name='Duka la Mpangilio',
            slug='duka-la-mpangilio',
            whatsapp_number='255733333333',
        )

    def make_product(self, name, order=None, featured=False):
        kwargs = dict(
            store=self.store,
            name=name,
            price=1000,
            stock=5,
            is_featured=featured,
        )
        if order is not None:
            kwargs['display_order'] = order
        return Product.objects.create(**kwargs)

    def ordered_names(self):
        return list(self.store.products.values_list('name', flat=True))

    def test_default_position_is_last(self):
        """Bidhaa isiyowekwa nafasi inaonekana mwisho (999)."""
        product = self.make_product('Bila nafasi')
        self.assertEqual(product.display_order, 999)

    def test_seller_position_is_respected(self):
        self.make_product('Tatu', 3)
        self.make_product('Kwanza', 1)
        self.make_product('Pili', 2)

        self.assertEqual(self.ordered_names(), ['Kwanza', 'Pili', 'Tatu'])

    def test_products_without_position_come_last(self):
        self.make_product('Isiyo na nafasi')
        self.make_product('Nafasi ya kwanza', 1)

        self.assertEqual(self.ordered_names(), ['Nafasi ya kwanza', 'Isiyo na nafasi'])

    def test_featured_breaks_ties(self):
        self.make_product('Kawaida', 1)
        self.make_product('Pendwa', 1, featured=True)

        self.assertEqual(self.ordered_names()[0], 'Pendwa')

    def test_storefront_shows_priority_products_first(self):
        self.make_product('Tatu', 3)
        self.make_product('Kwanza', 1)

        request = self.factory.get(f'/@{self.store.slug}/')
        request.user = AnonymousUser()
        SessionMiddleware(lambda r: None).process_request(request)
        request.session.save()

        response = store_home_view(request, slug=self.store.slug)
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertLess(html.index('Kwanza'), html.index('Tatu'))


class ImageOptimizationTests(TestCase):
    """Picha zilizopakiwa hubadilishwa kuwa WebP iliyobanwa na kupunguzwa."""

    def setUp(self):
        self.storage_override = override_settings(STORAGES={
            'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
            'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
        })
        self.storage_override.enable()

        self.user = User.objects.create_user(
            username='mpiga_picha',
            password='password123',
            phone_number='0777777777',
            is_seller=True,
        )
        self.store = Store.objects.create(
            owner=self.user,
            name='Duka la Picha',
            slug='duka-la-picha',
            whatsapp_number='255777777777',
        )

    def tearDown(self):
        self.storage_override.disable()

    def open_image(self, field_file):
        field_file.open('rb')
        try:
            image = PILImage.open(field_file)
            image.load()
            return image
        finally:
            field_file.close()

    def make_image(self, size, fmt='JPEG', mode='RGB'):
        buffer = BytesIO()
        PILImage.new(mode, size, (200, 40, 40)).save(buffer, format=fmt)
        return SimpleUploadedFile(
            f'picha.{fmt.lower()}',
            buffer.getvalue(),
            content_type=f'image/{fmt.lower()}',
        )

    def test_large_product_image_becomes_resized_webp(self):
        product = Product.objects.create(
            store=self.store,
            name='Bidhaa iliyo na picha',
            price=10000,
            stock=2,
            main_image=self.make_image((2400, 1800)),
        )

        self.assertTrue(product.main_image.name.endswith('.webp'))

        image = self.open_image(product.main_image)
        self.assertEqual(image.format, 'WEBP')
        self.assertLessEqual(max(image.size), 1600)

    def test_small_image_keeps_original_size(self):
        product = Product.objects.create(
            store=self.store,
            name='Picha ndogo',
            price=5000,
            stock=1,
            main_image=self.make_image((800, 600)),
        )

        image = self.open_image(product.main_image)
        self.assertEqual(image.format, 'WEBP')
        self.assertEqual(image.size, (800, 600))

    def test_transparent_png_is_flattened_to_webp(self):
        product = Product.objects.create(
            store=self.store,
            name='Picha ya PNG',
            price=7000,
            stock=1,
            main_image=self.make_image((600, 600), fmt='PNG', mode='RGBA'),
        )

        image = self.open_image(product.main_image)
        self.assertEqual(image.format, 'WEBP')
        self.assertEqual(image.mode, 'RGB')
