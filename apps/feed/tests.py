from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.products.models import Category, Product
from apps.stores.models import Store

from .models import Comment, Follow, Like, Post, PostMedia, PostProduct, Save

User = get_user_model()


class FeedTestBase(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='juma', password='password123')
        self.buyer = User.objects.create_user(username='asha', password='password123')
        self.store = Store.objects.create(
            owner=self.owner,
            name='Juma Fashions',
            slug='juma-fashions',
            whatsapp_number='255712345678',
            location='Kariakoo, Dar es Salaam',
        )
        self.category = Category.objects.create(store=self.store, name='Nguo')
        self.product = Product.objects.create(
            store=self.store,
            category=self.category,
            name='Shati la Kitenge',
            price=25000,
            stock=5,
        )
        # The product signal auto-creates a post; these tests use an explicit one.
        Post.objects.filter(is_auto=True).delete()
        self.post = Post.objects.create(store=self.store, caption='Shati jipya la kitenge')
        PostMedia.objects.create(post=self.post, media_type='image')
        PostProduct.objects.create(post=self.post, product=self.product)

    def login_buyer(self):
        self.client.force_login(self.buyer)


class PostModelTests(FeedTestBase):
    def test_primary_product_and_price(self):
        self.assertEqual(self.post.primary_product, self.product)
        self.assertEqual(self.post.price, self.product.final_price)
        self.assertTrue(self.post.is_shoppable)

    def test_post_url(self):
        self.assertEqual(self.post.get_absolute_url(), reverse('feed:post_detail', args=[self.post.pk]))

    def test_new_product_creates_feed_post(self):
        product = Product.objects.create(
            store=self.store,
            name='Suruali ya Jeans',
            price=30000,
            stock=3,
        )
        link = PostProduct.objects.filter(product=product).select_related('post').first()
        self.assertIsNotNone(link)
        self.assertTrue(link.post.is_auto)
        self.assertEqual(link.post.store, self.store)


class FeedVisibilityTests(FeedTestBase):
    def test_home_lists_published_post(self):
        response = self.client.get(reverse('feed:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Shati la Kitenge')
        self.assertContains(response, self.store.name)

    def test_home_hides_unpublished_post(self):
        self.post.is_published = False
        self.post.save(update_fields=['is_published'])
        response = self.client.get(reverse('feed:home'))
        self.assertNotContains(response, 'Shati la Kitenge')

    def test_home_hides_posts_from_inactive_store(self):
        self.store.is_active = False
        self.store.save(update_fields=['is_active'])
        response = self.client.get(reverse('feed:home'))
        self.assertNotContains(response, 'Shati la Kitenge')

    def test_landing_moved_and_home_is_feed(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        landing = self.client.get(reverse('landing'))
        self.assertEqual(landing.status_code, 200)
        self.assertContains(landing, 'NUNUA KWANGU GIVES YOU BOTH.')


class PostDetailTests(FeedTestBase):
    def test_detail_increments_views(self):
        url = reverse('feed:post_detail', args=[self.post.pk])
        self.client.get(url)
        self.post.refresh_from_db()
        self.assertEqual(self.post.views_count, 1)

    def test_detail_shows_product_and_cta(self):
        response = self.client.get(reverse('feed:post_detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Shati la Kitenge')
        self.assertContains(response, 'Nunua sasa')
        self.assertNotContains(response, 'Maoni (')


class ExploreAndSearchTests(FeedTestBase):
    def test_explore_filters_by_category(self):
        response = self.client.get(reverse('feed:explore'), {'category': 'Nguo'})
        self.assertContains(response, 'Shati la Kitenge')

        response = self.client.get(reverse('feed:explore'), {'category': 'Viatu'})
        self.assertNotContains(response, 'Shati la Kitenge')

    def test_search_redirects_to_explore(self):
        response = self.client.get(reverse('feed:search'), {'q': 'kitenge'})
        self.assertRedirects(
            response,
            f"{reverse('feed:explore')}?q=kitenge",
            status_code=301,
            fetch_redirect_response=False,
        )

    def test_explore_searches_products_stores_and_posts(self):
        response = self.client.get(reverse('feed:explore'), {'q': 'kitenge'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Shati la Kitenge')
        self.assertContains(response, 'Juma Fashions')

    def test_store_profile_redirects_to_storefront(self):
        response = self.client.get(reverse('feed:store_profile', args=[self.store.slug]))
        self.assertRedirects(
            response,
            reverse('storefront:store_home', args=[self.store.slug]),
            status_code=301,
            fetch_redirect_response=False,
        )


class LikeSaveFollowTests(FeedTestBase):
    def test_like_requires_login(self):
        response = self.client.post(reverse('feed:like_toggle', args=[self.post.pk]))
        self.assertEqual(response.status_code, 401)
        self.assertEqual(Like.objects.count(), 0)

    def test_like_toggles(self):
        self.login_buyer()
        url = reverse('feed:like_toggle', args=[self.post.pk])

        response = self.client.post(url)
        self.assertJSONEqual(response.content, {'ok': True, 'active': True, 'count': 1})
        self.assertEqual(Like.objects.count(), 1)

        response = self.client.post(url)
        self.assertJSONEqual(response.content, {'ok': True, 'active': False, 'count': 0})
        self.assertEqual(Like.objects.count(), 0)

    def test_save_toggles(self):
        self.login_buyer()
        url = reverse('feed:save_toggle', args=[self.post.pk])
        response = self.client.post(url)
        self.assertTrue(response.json()['active'])
        self.assertEqual(Save.objects.count(), 1)

    def test_follow_toggles(self):
        self.login_buyer()
        url = reverse('feed:follow_toggle', args=[self.store.slug])
        response = self.client.post(url)
        self.assertJSONEqual(response.content, {'ok': True, 'following': True, 'count': 1})

        response = self.client.post(url)
        self.assertJSONEqual(response.content, {'ok': True, 'following': False, 'count': 0})

    def test_owner_cannot_follow_own_store(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('feed:follow_toggle', args=[self.store.slug]))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Follow.objects.count(), 0)

    def test_feed_card_has_no_account_gated_social_actions(self):
        response = self.client.get(reverse('feed:home'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Penda post')
        self.assertNotContains(response, 'Hifadhi post')
        self.assertNotContains(response, 'data-nk-toggle')
        self.assertNotContains(response, 'Unafuata')

    def test_home_works_for_guests_without_login(self):
        response = self.client.get(reverse('feed:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Shati la Kitenge')


class CommentTests(FeedTestBase):
    def test_login_required_redirects(self):
        response = self.client.post(
            reverse('feed:comment_create', args=[self.post.pk]),
            {'body': 'Habari'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])
        self.assertEqual(Comment.objects.count(), 0)

    def test_creates_comment(self):
        self.login_buyer()
        response = self.client.post(
            reverse('feed:comment_create', args=[self.post.pk]),
            {'body': 'Habari, nauliza bei.'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Comment.objects.count(), 1)

    def test_blocks_links_and_phone_numbers(self):
        self.login_buyer()
        for body in ('Piga 0712345678', 'Tembelea https://spam.example'):
            self.client.post(
                reverse('feed:comment_create', args=[self.post.pk]),
                {'body': body},
            )
        self.assertEqual(Comment.objects.count(), 0)
