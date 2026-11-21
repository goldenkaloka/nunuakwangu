from django.conf import settings


class NoCacheHTMLMiddleware:
    """
    Wakati wa development, zuia browser kuhifadhi kurasa za HTML.

    Bila hii, browser inaweza kuonyesha template ya zamani baada ya mabadiliko,
    hata baada ya server kuanzishwa upya.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if settings.DEBUG and response.get('Content-Type', '').startswith('text/html'):
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        return response
