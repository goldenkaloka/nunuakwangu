from django.http import HttpResponse


class SellerApiCorsMiddleware:
    """CORS kwa API ya muuzaji: token pekee (hakuna cookies), hivyo origin yoyote.

    Pia inaruhusu picha za bidhaa (/media/) kwa app ya Flutter web,
    ambayo inazichukua kwa fetch yenye mahitaji ya CORS.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/api/seller/'):
            if request.method == 'OPTIONS':
                response = HttpResponse(status=204)
                self._decorate(response)
                return response
            response = self.get_response(request)
            self._decorate(response)
            return response
        if request.path.startswith('/media/'):
            if request.method == 'OPTIONS':
                response = HttpResponse(status=204)
                self._decorate_media(response)
                return response
            response = self.get_response(request)
            self._decorate_media(response)
            return response
        return self.get_response(request)

    @staticmethod
    def _decorate(response):
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Authorization, Content-Type'
        response['Access-Control-Max-Age'] = '600'

    @staticmethod
    def _decorate_media(response):
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, OPTIONS'