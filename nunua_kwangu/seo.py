import json

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.contrib.sitemaps.views import sitemap as django_sitemap
from django.http import HttpResponse
from django.urls import reverse
from django.utils.safestring import mark_safe

from apps.feed.models import Post
from apps.products.models import Product
from apps.stores.models import Store


def json_ld(data):
    """Serialize JSON-LD safely for embedding inside a <script> tag."""
    serialized = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return mark_safe(serialized.replace('<', '\\u003c'))


class LandingSitemap(Sitemap):
    priority = 1.0
    changefreq = 'weekly'

    def items(self):
        return ['landing']

    def location(self, item):
        return reverse(item)


class StoreSitemap(Sitemap):
    priority = 0.9
    changefreq = 'daily'

    def items(self):
        return Store.objects.filter(is_active=True).order_by('-updated_at')

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('storefront:store_home', args=[obj.slug])


class ProductSitemap(Sitemap):
    priority = 0.8
    changefreq = 'weekly'

    def items(self):
        return (
            Product.objects.filter(is_active=True, store__is_active=True)
            .select_related('store')
            .order_by('-updated_at')
        )

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse(
            'storefront:product_detail', args=[obj.store.slug, obj.slug]
        )


class PostSitemap(Sitemap):
    priority = 0.8
    changefreq = 'daily'

    def items(self):
        return (
            Post.objects.filter(is_published=True, store__is_active=True)
            .select_related('store')
            .order_by('-updated_at')
        )

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('feed:post_detail', args=[obj.pk])


class PolicySitemap(Sitemap):
    priority = 0.3
    changefreq = 'monthly'

    def items(self):
        return ['privacy', 'terms', 'returns']

    def location(self, item):
        return reverse(item)


SITEMAPS = {
    'static': LandingSitemap,
    'stores': StoreSitemap,
    'products': ProductSitemap,
    'posts': PostSitemap,
    'policies': PolicySitemap,
}


def sitemap_xml(request, sitemaps):
    """Serve sitemap.xml without Django's default noindex response header.

    Django's sitemap view sets ``X-Robots-Tag: noindex`` on the sitemap
    response, which makes Google Search Console report the sitemap as
    invalid.
    """
    response = django_sitemap(request, sitemaps)
    response.headers.pop('X-Robots-Tag', None)
    return response


def robots_txt(request):
    base = (settings.BASE_URL or '').rstrip('/')
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /dashboard/',
        'Disallow: /accounts/',
        'Disallow: /admin/',
        'Disallow: /api/',
        'Disallow: /healthz',
        'Disallow: /*/checkout/',
        'Disallow: /*/order/',
        'Disallow: /*/cart/',
        '',
        f'Sitemap: {base}/sitemap.xml',
        '',
    ]
    return HttpResponse('\n'.join(lines), content_type='text/plain')
