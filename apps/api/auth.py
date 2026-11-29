import json
from functools import wraps

from django.http import JsonResponse

from apps.stores.models import Store

from .models import ApiToken


def fail(message, status=400, code=None):
    payload = {'error': message}
    if code:
        payload['code'] = code
    return JsonResponse(payload, status=status)


def ok(payload, status=200):
    return JsonResponse(payload, status=status)


def body(request):
    try:
        data = json.loads(request.body or b'{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def seller_required(view):
    """Inatafuta token ya `Authorization: Bearer ...` na kuiweka kwenye request."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        header = request.headers.get('Authorization', '')
        key = header[7:].strip() if header.lower().startswith('bearer ') else ''
        token = (
            ApiToken.objects.select_related('user').filter(key=key).first()
            if key else None
        )
        if token is None or not token.user.is_active:
            return fail('Kipindi kimeisha. Ingia tena.', 401, 'unauthorized')
        token.touch()
        request.user = token.user
        request.api_token = token
        try:
            request.store = token.user.store
        except Store.DoesNotExist:
            return fail('Duka halipo. Kamilisha usajili kwenye tovuti kwanza.', 409, 'store_missing')
        return view(request, *args, **kwargs)

    return wrapper