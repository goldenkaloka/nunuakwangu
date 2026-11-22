import hashlib
import hmac
import json
import logging
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.orders.models import Order
from apps.orders.services import confirm_order_payment

logger = logging.getLogger(__name__)

SIGNATURE_HEADER = 'HTTP_X_MALIPOPAY_SIGNATURE'


def _signature_is_valid(request):
    """
    Hukagua HMAC-SHA256 ya mwili wa webhook dhidi ya MALIPOPAY_WEBHOOK_SECRET.

    Bila secret iliyowekwa, webhook inakataliwa kabisa (fail closed) — sivyo
    mtu yeyote anayejua namba ya oda anaweza kuiweka 'paid'.
    """
    secret = getattr(settings, 'MALIPOPAY_WEBHOOK_SECRET', '').strip()
    if not secret:
        logger.error(
            "[MalipoPay Webhook] MALIPOPAY_WEBHOOK_SECRET haijawekwa; "
            "webhook imekataliwa."
        )
        return False

    provided = request.META.get(SIGNATURE_HEADER, '').strip().lower()
    if not provided:
        return False

    expected = hmac.new(secret.encode('utf-8'), request.body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


def _amount_matches(order, raw_amount):
    if raw_amount is None:
        return True
    try:
        amount = Decimal(str(raw_amount)).quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError, ValueError):
        return False
    return amount == order.total_amount.quantize(Decimal('0.01'))


@csrf_exempt
def malipopay_webhook(request):
    """
    Webhook ya kupokea taarifa za moja kwa moja (real-time callbacks)
    kutoka MalipoPay pale mteja anapokamilisha kuweka PIN ya malipo.

    Kila ombi lazima liwe na sahihi ya HMAC kwenye header
    X-MalipoPay-Signature = hex(HMAC_SHA256(raw_body, MALIPOPAY_WEBHOOK_SECRET)).
    """
    if request.method != 'POST':
        return HttpResponse("Method Not Allowed", status=405)

    if not _signature_is_valid(request):
        logger.warning("[MalipoPay Webhook] Ombi lilikataliwa: sahihi si sahihi.")
        return JsonResponse({'status': 'error', 'message': 'Invalid signature'}, status=403)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        logger.error(f"[MalipoPay Webhook] Invalid JSON payload: {e}")
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)

    data = payload.get('data', payload)
    reference = data.get('reference') or data.get('order_number') or payload.get('reference')
    status = str(data.get('status', payload.get('status', ''))).upper()

    if not reference:
        return JsonResponse({'status': 'ignored', 'message': 'Reference missing'}, status=200)

    logger.info("[MalipoPay Webhook] reference=%s status=%s", reference, status)

    if status in ('SUCCESS', 'PAID', 'COMPLETED'):
        order = (
            Order.objects.filter(order_number=reference).first()
            or Order.objects.filter(payment_reference=reference).first()
        )
        if not order:
            return JsonResponse({'status': 'ignored', 'message': 'Order not found'}, status=200)

        if not _amount_matches(order, data.get('amount')):
            logger.error(
                "[MalipoPay Webhook] Amount mismatch for order %s: got %s, expected %s",
                order.order_number, data.get('amount'), order.total_amount,
            )
            return JsonResponse({'status': 'ignored', 'message': 'Amount mismatch'}, status=200)

        order, changed = confirm_order_payment(order.pk)
        if changed:
            logger.info("[MalipoPay Webhook] Oda #%s imelipwa na kuthibitishwa.", order.order_number)
        return JsonResponse({'status': 'success', 'order': order.order_number, 'paid': True})

    return JsonResponse({'status': 'received', 'reference': reference, 'status_code': status})
