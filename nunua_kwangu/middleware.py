from django.conf import settings


class NoCacheHTMLMiddleware:
    """Prevent browsers from showing protected pages after logout.

    Dashboard/account pages (and any page seen while logged in) must not be
    served from the HTTP cache or the back/forward cache. Without this, the
    back button can reveal a dashboard whose session is already gone.
    """

    PROTECTED_PREFIXES = ('/dashboard/', '/accounts/')

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not response.get('Content-Type', '').startswith('text/html'):
            return response

        protected = request.path.startswith(self.PROTECTED_PREFIXES)
        logged_in = getattr(getattr(request, 'user', None), 'is_authenticated', False)
        if settings.DEBUG or protected or logged_in:
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        return response
