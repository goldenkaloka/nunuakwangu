from django.conf import settings
from django.conf.urls.static import static as static_files
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import include, path, re_path

from apps.storefront.views import (
    legacy_at_store_redirect,
    product_short_link_view,
    tanzania_regions_api,
)
from apps.stores.trust_views import report_problem_view, trust_center_view
from nunua_kwangu.seo import SITEMAPS, json_ld, robots_txt, sitemap_xml


def healthz(request):
    """Lightweight health probe for Docker/nginx."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        return JsonResponse({'status': 'ok'})
    except Exception:
        return JsonResponse({'status': 'unhealthy'}, status=503)


def policy_page(request, template, title, description):
    request.seo = {
        'title': title,
        'description': description,
        'og_type': 'article',
    }
    return render(request, template)


def privacy_view(request):
    return policy_page(
        request,
        'policies/privacy.html',
        'Sera ya Faragha - Nunua Kwangu',
        'Jinsi Nunua Kwangu inavyokusanya, kutumia na kulinda taarifa zako.',
    )


def terms_view(request):
    return policy_page(
        request,
        'policies/terms.html',
        'Masharti ya Matumizi - Nunua Kwangu',
        'Masharti yanayosimamia matumizi ya jukwaa la Nunua Kwangu.',
    )


def returns_view(request):
    return policy_page(
        request,
        'policies/returns.html',
        'Sera ya Kurudisha Bidhaa - Nunua Kwangu',
        'Jinsi ya kurudisha bidhaa au kutatua tatizo la oda kwenye Nunua Kwangu.',
    )


def landing_page(request):
    """
    Nunua Kwangu Platform Homepage - explaining the product and allowing sellers to register.
    """
    base = settings.BASE_URL.rstrip('/')
    request.seo = {
        'title': 'Nunua Kwangu - Where trade is trusted',
        'description': (
            'Nunua Kwangu puts your whole shop on one permanent link, with payment held until the '
            'buyer confirms receipt.'
        ),
        'canonical': f'{base}/kwa-wauzaji/',
        'og_type': 'website',
    }
    structured_data = json_ld({
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Organization',
                'name': settings.PLATFORM_NAME,
                'url': f'{base}/',
                'logo': f'{base}{static("pwa/icon-512.png")}',
                'description': (
                    'Nunua Kwangu is a Tanzanian storefront platform that brings a clear process '
                    'to the space between payment and delivery.'
                ),
            },
            {
                '@type': 'WebSite',
                'name': settings.PLATFORM_NAME,
                'url': f'{base}/',
                'inLanguage': 'en',
            },
        ],
    })

    return render(request, 'landing.html', {
        'structured_data': structured_data,
    })

urlpatterns = [
    # HEALTH CHECK (Docker / nginx)
    path('healthz', healthz, name='healthz'),

    # SEO
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap_xml, {'sitemaps': SITEMAPS}, name='sitemap'),

    # 1. SUPERUSER ONLY (Django Admin)
    path('admin/', admin.site.urls),

    # 2. SELLER AUTHENTICATION
    path('accounts/', include('apps.accounts.urls', namespace='accounts')),

    # 3. SELLER DASHBOARD (PWA)
    path('dashboard/', include('apps.dashboard.urls', namespace='dashboard')),

    # 4. PUBLIC SOCIAL COMMERCE FEED (homepage) + SELLER LANDING + POLICIES
    path('', include('apps.feed.urls', namespace='feed')),
    path('kwa-wauzaji/', landing_page, name='landing'),
    path('privacy/', privacy_view, name='privacy'),
    path('terms/', terms_view, name='terms'),
    path('returns/', returns_view, name='returns'),
    path('nunua-salama/', trust_center_view, name='trust_center'),
    path('ripoti/', report_problem_view, name='report_problem'),

    # TANZANIA LOCATIONS API
    path('api/tanzania/regions/', tanzania_regions_api, name='global_tanzania_regions_api'),

    # PAYMENT GATEWAYS & WEBHOOKS
    path('api/gateways/', include('apps.gateways.urls', namespace='gateways')),

    # SELLER MOBILE APP API
    path('api/seller/', include('apps.api.urls', namespace='seller_api')),

    # 5. PUBLIC STOREFRONTS (plain /store/store-slug/ links; old /@store-slug/ redirects)
    path('l/<str:code>/', product_short_link_view, name='product_short_link'),
    re_path(r'^@(?P<slug>[\w-]+)(?P<rest>/.*)?$', legacy_at_store_redirect, name='legacy_store_redirect'),
    path('store/<str:slug>/', include('apps.storefront.urls', namespace='storefront')),
]

if settings.DEBUG:
    urlpatterns += static_files(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static_files(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
