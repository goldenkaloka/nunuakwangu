from django.conf import settings


def brand(request):
    return {
        'platform_name': settings.PLATFORM_NAME,
        'platform_tagline': settings.PLATFORM_TAGLINE,
        'support_phone': settings.PLATFORM_SUPPORT_PHONE,
    }
