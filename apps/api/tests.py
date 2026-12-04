import io
import json
from datetime import timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.feed.models import Post
from apps.orders.models import Order, OrderItem, Payout, Wallet
from apps.products.models import Product
from apps.stores.models import Store

from .models import ApiToken


def image_upload(name='picha.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (16, 16), '#B4F078').save(buffer, 'PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


class SellerApiTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='juma', password='juma123', first_name='Juma',
            phone_number='0712345678',
        )
        self.store = Store.objects.create(
            owner=self.user, name='Juma Fashions', slug='juma-fashions',
            whatsapp_number='255712345678',
        )
        self.token = ApiToken.issue(self.user)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {self.token.key}'
        self.product = Product.objects.create(
            store=self.store, name='Kitenge Dress', price=Decimal('45000'), stock=4,
        )
        self.held_order = Order.objects.create(
            store=self.store, customer_name='Amina Mwinyi',
            customer_phone='0754000111', delivery_address='Kariakoo',
            total_amount=Decimal('45000'), payment_status='paid',
            status='confirmed', is_protected=True,
        )
        OrderItem.objects.create(
            order=self.held_order, product=self.product,
            product_name='Kitenge Dress', unit_price=Decimal('45000'), quantity=1,
        )
        self.pending_order = Order.objects.create(
            store=self.store, customer_name='Neema Paul',
            customer_phone='0754000222', delivery_address='Mbezi',
            total_amount=Decimal('32000'),
        )

    def post(self, path, payload=None):
        return self.client.post(
            path, data=json.dumps(payload or {}),
            content_type='application/json',
        )

    def test_login_with_phone_returns_token_and_store(self):
        response = self.client.post(
            '/api/seller/v1/login/',
            data=json.dumps({'phone': '0712345678', 'password': 'juma123'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['seller']['first_name'], 'Juma')
        self.assertEqual(data['store']['slug'], 'juma-fashions')
        self.assertEqual(data['store']['link'], 'nunuakwangu.com/store/juma-fashions')
        self.assertTrue(ApiToken.objects.filter(key=data['token']).exists())

    def test_login_rejects_wrong_password_and_user_without_store(self):
        bad = self.client.post(
            '/api/seller/v1/login/',
            data=json.dumps({'phone': '0712345678', 'password': 'nope'}),
            content_type='application/json',
        )
        self.assertEqual(bad.status_code, 401)

        User.objects.create_user(username='newbie', password='pass123', phone_number='0700000001')
        no_store = self.client.post(
            '/api/seller/v1/login/',
            data=json.dumps({'phone': '0700000001', 'password': 'pass123'}),
            content_type='application/json',
        )
        self.assertEqual(no_store.status_code, 409)
        self.assertEqual(no_store.json()['code'], 'store_missing')

    def test_overview_requires_token(self):
        response = self.client.get('/api/seller/v1/overview/', HTTP_AUTHORIZATION='')
        self.assertEqual(response.status_code, 401)

    def test_overview_reports_real_totals(self):
        response = self.client.get('/api/seller/v1/overview/')
        self.assertEqual(response.status_code, 200)
        stats = response.json()['stats']
        self.assertEqual(stats['sales_today'], 45000)
        self.assertEqual(stats['new_orders'], 2)
        self.assertEqual(stats['goal_done'], 1)
        self.assertEqual(stats['products_count'], 1)
        self.assertEqual(stats['protected_total'], int(self.held_order.seller_amount))
        trend = stats['sales_trend']
        self.assertEqual(len(trend), 7)
        self.assertEqual(trend[-1]['total'], 45000)

    def test_create_product_generates_placeholder_image(self):
        response = self.post('/api/seller/v1/products/', {
            'name': 'Ankara Shirt', 'price': 28000, 'stock': 6,
        })
        self.assertEqual(response.status_code, 201)
        product = Product.objects.get(name='Ankara Shirt')
        self.assertTrue(product.main_image)
        self.assertEqual(response.json()['product']['price'], 28000)

        invalid = self.post('/api/seller/v1/products/', {'name': 'Bila Bei'})
        self.assertEqual(invalid.status_code, 400)

    def test_product_payload_includes_share_links(self):
        product = self.client.get('/api/seller/v1/products/').json()['products'][0]
        self.assertEqual(product['slug'], 'kitenge-dress')
        self.assertEqual(product['share_code'], f'NK{self.product.pk}')
        self.assertTrue(
            product['url'].endswith('/store/juma-fashions/p/kitenge-dress/')
        )
        self.assertTrue(
            product['short_url'].endswith(f'/l/NK{self.product.pk}/')
        )

    def test_short_link_redirects_to_product_page(self):
        response = self.client.get(f'/l/NK{self.product.pk}/', {'src': 'wa'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response['Location'],
            '/store/juma-fashions/p/kitenge-dress/?src=wa',
        )

        defaults = self.client.get(f'/l/NK{self.product.pk}/')
        self.assertEqual(
            defaults['Location'],
            '/store/juma-fashions/p/kitenge-dress/?src=link',
        )

        self.assertEqual(self.client.get('/l/XX1/').status_code, 404)
        self.assertEqual(self.client.get('/l/NK99999/').status_code, 404)

        self.product.is_active = False
        self.product.save()
        self.assertEqual(
            self.client.get(f'/l/NK{self.product.pk}/').status_code, 404,
        )

    def test_orders_buckets_and_delivery(self):
        listing = self.client.get('/api/seller/v1/orders/')
        self.assertEqual(listing.status_code, 200)
        buckets = {o['bucket'] for o in listing.json()['orders']}
        self.assertEqual(buckets, {'wamelipa', 'mpya'})

        delivered = self.post(f'/api/seller/v1/orders/{self.held_order.pk}/deliver/')
        self.assertEqual(delivered.status_code, 200)
        self.held_order.refresh_from_db()
        self.assertEqual(self.held_order.status, 'delivered')
        self.assertIsNotNone(self.held_order.delivered_at)

        again = self.post(f'/api/seller/v1/orders/{self.held_order.pk}/deliver/')
        self.assertEqual(again.status_code, 409)

        other_store = Store.objects.create(
            owner=User.objects.create_user(username='other', password='x'),
            name='Other', slug='other', whatsapp_number='255700000000',
        )
        foreign = Order.objects.create(
            store=other_store, customer_name='X', customer_phone='07',
            delivery_address='Y', total_amount=Decimal('1000'),
        )
        not_found = self.post(f'/api/seller/v1/orders/{foreign.pk}/deliver/')
        self.assertEqual(not_found.status_code, 404)

    def test_money_lists_hold_and_payouts(self):
        Wallet.objects.get_or_create(store=self.store)
        Payout.objects.create(
            store=self.store, gross_amount=Decimal('100000'),
            platform_fee=Decimal('1500'), net_amount=Decimal('98500'),
            account_number='255712345678', recipient_name='Juma',
        )
        response = self.client.get('/api/seller/v1/money/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['held_total'], int(self.held_order.seller_amount))
        self.assertEqual(len(data['payouts']), 1)

    def test_withdraw_without_eligible_money_returns_409(self):
        response = self.post('/api/seller/v1/money/withdraw/')
        self.assertEqual(response.status_code, 409)
        self.assertIn('Malipo', response.json()['error'])

    def test_product_update_with_discount_category_and_delete(self):
        response = self.post(f'/api/seller/v1/products/{self.product.pk}/', {
            'name': 'Kitenge Dress XL',
            'price': 48000,
            'discount_price': 42000,
            'stock': 3,
            'description': 'Ubora wa juu',
            'category_name': 'Nguo',
            'is_active': False,
        })
        self.assertEqual(response.status_code, 200)
        product = response.json()['product']
        self.assertEqual(product['name'], 'Kitenge Dress XL')
        self.assertEqual(product['final_price'], 42000)
        self.assertEqual(product['discount_percent'], 12)
        self.assertEqual(product['category'], 'Nguo')
        self.assertFalse(product['active'])
        self.assertEqual(Product.objects.get(pk=self.product.pk).stock, 3)

        listing = self.client.get('/api/seller/v1/products/')
        self.assertEqual(listing.json()['categories'][0]['name'], 'Nguo')

        invalid = self.post(f'/api/seller/v1/products/{self.product.pk}/', {
            'discount_price': 50000,
        })
        self.assertEqual(invalid.status_code, 400)

        deleted = self.post(f'/api/seller/v1/products/{self.product.pk}/delete/')
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())
        missing = self.post(f'/api/seller/v1/products/{self.product.pk}/', {
            'name': 'Hakuna',
        })
        self.assertEqual(missing.status_code, 404)

    def test_categories_create_rejects_duplicates(self):
        first = self.post('/api/seller/v1/categories/', {'name': 'Viatu'})
        self.assertEqual(first.status_code, 201)
        duplicate = self.post('/api/seller/v1/categories/', {'name': 'viatu'})
        self.assertEqual(duplicate.status_code, 400)
        listing = self.client.get('/api/seller/v1/categories/')
        self.assertEqual(listing.json()['categories'][0]['name'], 'Viatu')

    def test_order_payload_has_customer_and_payment_details(self):
        listing = self.client.get('/api/seller/v1/orders/')
        held = next(
            o for o in listing.json()['orders'] if o['id'] == self.held_order.pk
        )
        self.assertEqual(held['region'], 'Dar es Salaam')
        self.assertEqual(held['address'], 'Kariakoo')
        self.assertEqual(held['payment_method'], 'mobile_money')
        self.assertEqual(held['payment_method_label'], 'Malipo mtandaoni (Admin)')
        self.assertEqual(held['payment_status_label'], 'Imelipwa')
        self.assertEqual(len(held['items']), 1)
        self.assertEqual(held['items'][0]['name'], 'Kitenge Dress')
        self.assertGreater(held['seller_amount'], 0)

    def test_seller_cannot_manually_mark_paid_and_confirm_payment_is_idempotent(self):
        response = self.post(f'/api/seller/v1/orders/{self.pending_order.pk}/paid/')
        self.assertEqual(response.status_code, 403)

        from apps.orders.services import confirm_order_payment
        order, changed = confirm_order_payment(self.pending_order.pk)
        self.assertTrue(changed)
        self.assertEqual(order.payment_status, 'paid')
        self.assertEqual(order.status, 'confirmed')
        self.assertTrue(order.is_protected)
        self.assertTrue(order.delivery_otp)

        wallet = Wallet.objects.get(store=self.store)
        self.pending_order.refresh_from_db()
        self.assertEqual(wallet.pending_balance, self.pending_order.seller_amount)

        _, again_changed = confirm_order_payment(self.pending_order.pk)
        self.assertFalse(again_changed)
        wallet.refresh_from_db()
        self.assertEqual(wallet.pending_balance, self.pending_order.seller_amount)

    def test_cancel_blocks_paid_orders_and_cancels_unpaid(self):
        blocked = self.post(f'/api/seller/v1/orders/{self.held_order.pk}/cancel/')
        self.assertEqual(blocked.status_code, 409)

        cancelled = self.post(f'/api/seller/v1/orders/{self.pending_order.pk}/cancel/')
        self.assertEqual(cancelled.status_code, 200)
        self.pending_order.refresh_from_db()
        self.assertEqual(self.pending_order.status, 'cancelled')

    def test_money_reports_withdraw_eligibility(self):
        held = self.client.get('/api/seller/v1/money/').json()
        self.assertFalse(held['can_withdraw'])
        self.assertEqual(held['held_count'], 1)

        self.pending_order.payment_status = 'paid'
        self.pending_order.status = 'confirmed'
        self.pending_order.is_protected = False
        self.pending_order.save()
        eligible = self.client.get('/api/seller/v1/money/').json()
        self.assertTrue(eligible['can_withdraw'])
        self.assertEqual(eligible['unsettled_count'], 1)
        self.assertEqual(
            eligible['unsettled_total'],
            int(self.pending_order.seller_amount),
        )

    def test_store_settings_update_normalizes_whatsapp(self):
        response = self.post('/api/seller/v1/store/', {
            'name': 'Juma Fashions & Lifestyle',
            'whatsapp_number': '0712000111',
            'location': 'Kariakoo, Dar es Salaam',
            'bio': 'Nguo za kisasa',
            'lipa_namba_type': 'M-Pesa Till',
            'lipa_namba_number': '5432100',
        })
        self.assertEqual(response.status_code, 200)
        store = response.json()['store']
        self.assertEqual(store['name'], 'Juma Fashions & Lifestyle')
        self.assertEqual(store['whatsapp'], '255712000111')
        self.assertEqual(store['location'], 'Kariakoo, Dar es Salaam')
        self.assertEqual(store['lipa_namba_type'], 'M-Pesa Till')
        self.store.refresh_from_db()
        self.assertEqual(self.store.bio, 'Nguo za kisasa')

        invalid = self.post('/api/seller/v1/store/', {'name': ''})
        self.assertEqual(invalid.status_code, 400)

    def test_product_image_and_gallery_uploads(self):
        response = self.client.post(
            f'/api/seller/v1/products/{self.product.pk}/image/',
            {'image': image_upload()},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.json()['product']['image'])
        self.assertEqual(response.json()['product']['gallery'], [])

        gallery = self.client.post(
            f'/api/seller/v1/products/{self.product.pk}/gallery/',
            {'images': [image_upload('a.png'), image_upload('b.png')]},
        )
        self.assertEqual(gallery.status_code, 200)
        images = gallery.json()['product']['gallery']
        self.assertEqual(len(images), 2)

        fill = self.client.post(
            f'/api/seller/v1/products/{self.product.pk}/gallery/',
            {
                'images': [
                    image_upload('c.png'),
                    image_upload('d.png'),
                    image_upload('e.png'),
                    image_upload('f.png'),
                ],
            },
        )
        self.assertEqual(fill.status_code, 200)
        self.assertEqual(len(fill.json()['product']['gallery']), 6)

        too_many = self.client.post(
            f'/api/seller/v1/products/{self.product.pk}/gallery/',
            {'image': image_upload('g.png')},
        )
        self.assertEqual(too_many.status_code, 400)

        removed = self.client.post(
            f'/api/seller/v1/products/{self.product.pk}/gallery/'
            f'{images[0]["id"]}/delete/',
        )
        self.assertEqual(removed.status_code, 200)
        self.assertEqual(len(removed.json()['product']['gallery']), 5)

    def test_banners_create_list_and_delete(self):
        missing = self.client.post(
            '/api/seller/v1/banners/',
            {'title': 'Ofa ya Ijumaa'},
        )
        self.assertEqual(missing.status_code, 400)

        created = self.client.post(
            '/api/seller/v1/banners/',
            {
                'title': 'Ofa ya Ijumaa',
                'subtitle': 'Punguzo la 30%',
                'image': image_upload('bango.png'),
                'product_id': self.product.pk,
                'cta_text': 'Nunua Sasa',
            },
        )
        self.assertEqual(created.status_code, 201)
        banner = created.json()['banner']
        self.assertEqual(banner['product_name'], 'Kitenge Dress')
        self.assertIsNotNone(banner['image'])

        listing = self.client.get('/api/seller/v1/banners/')
        self.assertEqual(len(listing.json()['banners']), 1)

        deleted = self.post(f'/api/seller/v1/banners/{banner["id"]}/delete/')
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(
            self.client.get('/api/seller/v1/banners/').json()['banners'], [],
        )

    def test_cancelled_orders_tab(self):
        self.post(f'/api/seller/v1/orders/{self.pending_order.pk}/cancel/')
        default = self.client.get('/api/seller/v1/orders/').json()['orders']
        cancelled = next(
            order for order in default
            if order['id'] == self.pending_order.pk
        )
        self.assertEqual(cancelled['bucket'], 'zilizoghairiwa')

        tab = self.client.get(
            '/api/seller/v1/orders/?tab=zilizoghairiwa',
        ).json()['orders']
        self.assertEqual([order['id'] for order in tab], [self.pending_order.pk])

        open_tab = self.client.get('/api/seller/v1/orders/?tab=mpya').json()['orders']
        self.assertNotIn(self.pending_order.pk, [o['id'] for o in open_tab])

    def test_store_slug_theme_experience_and_logo(self):
        updated = self.post('/api/seller/v1/store/', {
            'slug': 'juma-new',
            'theme_color': '#073B35',
            'experience': 'brand',
        })
        self.assertEqual(updated.status_code, 200)
        store = updated.json()['store']
        self.assertEqual(store['slug'], 'juma-new')
        self.assertEqual(store['link'], 'nunuakwangu.com/store/juma-new')
        self.assertEqual(store['theme_color'], '#073B35')
        self.assertEqual(store['experience'], 'brand')

        self.assertEqual(self.post('/api/seller/v1/store/', {'slug': ''}).status_code, 400)
        self.assertEqual(
            self.post('/api/seller/v1/store/', {'theme_color': 'green'}).status_code,
            400,
        )
        self.assertEqual(
            self.post('/api/seller/v1/store/', {'experience': 'nope'}).status_code,
            400,
        )

        Store.objects.create(
            owner=User.objects.create_user(username='other2', password='x'),
            name='Other', slug='taken', whatsapp_number='255700000001',
        )
        self.assertEqual(
            self.post('/api/seller/v1/store/', {'slug': 'taken'}).status_code,
            400,
        )

        logo = self.client.post(
            '/api/seller/v1/store/logo/',
            {'logo': image_upload('logo.png')},
        )
        self.assertEqual(logo.status_code, 200)
        self.assertIsNotNone(logo.json()['store']['logo'])

    def test_verify_delivery_otp_releases_protected_order(self):
        otp = self.held_order.generate_delivery_otp()
        self.held_order.save()

        bad = self.post(
            f'/api/seller/v1/orders/{self.held_order.pk}/verify-otp/',
            {'otp': '000000' if otp != '000000' else '111111'},
        )
        self.assertEqual(bad.status_code, 400)
        self.held_order.refresh_from_db()
        self.assertEqual(self.held_order.delivery_otp_attempts, 1)
        self.assertIsNone(self.held_order.buyer_confirmed_at)

        good = self.post(
            f'/api/seller/v1/orders/{self.held_order.pk}/verify-otp/',
            {'otp': otp},
        )
        self.assertEqual(good.status_code, 200)
        payload = good.json()['order']
        self.assertTrue(payload['otp_verified'])
        self.assertFalse(payload['otp_required'])
        self.assertFalse(payload['protection_holding'])
        self.assertEqual(payload['status'], 'delivered')

class SellerPostApiTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='asha', password='asha123', first_name='Asha',
            phone_number='0712000111',
        )
        self.store = Store.objects.create(
            owner=self.user, name='Asha Style', slug='asha-style',
            whatsapp_number='255712000111',
        )
        self.token = ApiToken.issue(self.user)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {self.token.key}'
        self.product = Product.objects.create(
            store=self.store, name='Shati la Kitenge', price=Decimal('30000'), stock=5,
        )

    def test_publish_multipart_post_with_photo_and_product(self):
        response = self.client.post(
            '/api/seller/v1/posts/',
            {
                'caption': 'Shati jipya leo',
                'product_id': str(self.product.pk),
                'images': image_upload('post.png'),
            },
        )
        self.assertEqual(response.status_code, 201)
        payload = response.json()['post']
        self.assertEqual(payload['caption'], 'Shati jipya leo')
        self.assertEqual(payload['product']['id'], self.product.pk)
        self.assertIsNotNone(payload['image'])
        self.assertIn('/post/', payload['url'])

    def test_publish_requires_photo_or_product(self):
        response = self.client.post(
            '/api/seller/v1/posts/',
            json.dumps({'caption': 'Tupu'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_publish_rejects_other_stores_product(self):
        other_user = User.objects.create_user(
            username='other', password='other123', phone_number='0712000222',
        )
        other_store = Store.objects.create(
            owner=other_user, name='Other Store', slug='other-store',
        )
        foreign = Product.objects.create(
            store=other_store, name='Foreign', price=Decimal('1000'), stock=1,
        )
        response = self.client.post(
            '/api/seller/v1/posts/',
            json.dumps({'product_id': foreign.pk}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_list_update_share_and_delete_post(self):
        created = self.client.post(
            '/api/seller/v1/posts/',
            json.dumps({'caption': 'Awali', 'product_id': self.product.pk}),
            content_type='application/json',
        )
        post_id = created.json()['post']['id']

        listed = self.client.get('/api/seller/v1/posts/')
        self.assertEqual(listed.status_code, 200)
        self.assertIn(post_id, [p['id'] for p in listed.json()['posts']])

        updated = self.client.post(
            f'/api/seller/v1/posts/{post_id}/',
            json.dumps({'caption': 'Mpya', 'is_published': False}),
            content_type='application/json',
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()['post']['caption'], 'Mpya')
        self.assertFalse(updated.json()['post']['is_published'])

        share = self.client.get(f'/api/seller/v1/posts/{post_id}/share/')
        self.assertEqual(share.status_code, 200)
        self.assertIn(self.product.name, share.json()['message'])
        self.assertTrue(share.json()['short_url'])

        deleted = self.client.post(f'/api/seller/v1/posts/{post_id}/delete/')
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(Post.objects.filter(pk=post_id).exists())
