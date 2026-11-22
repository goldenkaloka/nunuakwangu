from django.conf import settings
from django.templatetags.static import static

DEFAULT_TITLE = 'Nunua Kwangu - Fungua Duka Lako la Mtandaoni Bure Tanzania'
DEFAULT_DESCRIPTION = (
    'Fungua duka lako la mtandaoni bure Tanzania. Weka bidhaa, share link yako, '
    'na pokea oda moja kwa moja kupitia WhatsApp na malipo ya mobile money.'
)


def site_seo(request):
    """Default SEO values shared by every template.

    Views can override any of these by setting ``request.seo`` before render.
    """
    base = (getattr(settings, 'BASE_URL', '') or '').rstrip('/')
    if not base:
        base = request.build_absolute_uri('/').rstrip('/')

    canonical = f"{base}{request.path or '/'}"
    seo = dict(getattr(request, 'seo', None) or {})
    seo.setdefault('canonical', canonical)

    try:
        icon_path = static('pwa/icon-512.png')
    except Exception:
        icon_path = '/static/pwa/icon-512.png'

    return {
        'site_url': base,
        'seo': seo,
        'default_canonical': canonical,
        'default_title': DEFAULT_TITLE,
        'default_description': DEFAULT_DESCRIPTION,
        'default_og_image': f'{base}{icon_path}',
        'platform_name': settings.PLATFORM_NAME,
        'analytics_script_url': getattr(settings, 'ANALYTICS_SCRIPT_URL', ''),
        'analytics_domain': getattr(settings, 'ANALYTICS_DOMAIN', ''),
        'turnstile_site_key': getattr(settings, 'TURNSTILE_SITE_KEY', ''),
        'support_email': getattr(settings, 'PLATFORM_SUPPORT_EMAIL', ''),
    }
