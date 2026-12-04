import hashlib
import hmac
import json
import logging
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from apps.gateways.payments import WisoPayGateway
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


WISOPAY_SIGNATURE_HEADER = 'HTTP_X_WISOPAY_SIGNATURE'


def _wisopay_signature_is_valid(request):
    """
    Hukagua X-Wisopay-Signature = hex(HMAC_SHA256(raw_body, WISOPAY_WEBHOOK_SECRET)).

    Bila secret iliyowekwa, webhook inakataliwa (fail closed).
    """
    secret = getattr(settings, 'WISOPAY_WEBHOOK_SECRET', '').strip()
    if not secret:
        logger.error(
            '[WisoPay Webhook] WISOPAY_WEBHOOK_SECRET haijawekwa; webhook imekataliwa.'
        )
        return False

    provided = request.META.get(WISOPAY_SIGNATURE_HEADER, '').strip().lower()
    if not provided:
        return False

    expected = hmac.new(secret.encode('utf-8'), request.body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


def _handle_wisopay_payout_event(data):
    """Sasisha Payout ya muuzaji kutoka payout.completed/failed/reversed."""
    from apps.orders.models import Payout

    reference = (data.get('reference') or '').strip()
    if not reference:
        return None

    payout = Payout.objects.filter(payout_reference=reference).first()
    if not payout:
        return None

    new_status = WisoPayGateway.PAYOUT_STATUS_MAP.get(
        str(data.get('status', '')).upper(), ''
    )

    if new_status == 'failed' and payout.status in ('processing', 'completed'):
        # Pesa haijafika kwa muuzaji: fungua oda tena ili zilipwe.
        from apps.orders.services import fail_store_payout

        fail_store_payout(payout, reason=data.get('failure_reason') or 'payout.failed')
        return payout

    if new_status and payout.status != new_status:
        payout.status = new_status
        if new_status in ('completed', 'failed'):
            payout.processed_at = timezone.now()
        payout.save(update_fields=['status', 'processed_at'])
    return payout


@csrf_exempt
def wisopay_webhook(request):
    """
    Webhook ya WisoPay (payment.completed, payout.completed, n.k.).

    Kila ombi lazima liwe na sahihi ya HMAC kwenye header
    X-Wisopay-Signature. Kabla ya kuweka oda kuwa 'paid' tunathibitisha
    malipo tena kwa GET /v1/payments/{id} — webhook pekee haitoshi.
    """
    if request.method != 'POST':
        return HttpResponse('Method Not Allowed', status=405)

    if not _wisopay_signature_is_valid(request):
        logger.warning('[WisoPay Webhook] Ombi lilikataliwa: sahihi si sahihi.')
        return JsonResponse({'status': 'error', 'message': 'Invalid signature'}, status=403)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as exc:
        logger.error('[WisoPay Webhook] Invalid JSON payload: %s', exc)
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)

    event = str(payload.get('event', ''))
    data = payload.get('data') or {}
    logger.info('[WisoPay Webhook] event=%s id=%s', event, data.get('id'))

    if event.startswith('payout.'):
        payout = _handle_wisopay_payout_event(data)
        return JsonResponse({
            'status': 'success' if payout else 'ignored',
            'event': event,
        })

    if event != 'payment.completed':
        return JsonResponse({'status': 'ignored', 'event': event}, status=200)

    reference = (data.get('merchant_reference') or '').strip()
    payment_id = (data.get('id') or '').strip()
    order = (
        Order.objects.filter(order_number=reference).first()
        if reference else None
    ) or (
        Order.objects.filter(payment_reference=payment_id).first()
        if payment_id else None
    )
    if not order:
        return JsonResponse({'status': 'ignored', 'message': 'Order not found'}, status=200)

    if not _amount_matches(order, data.get('amount_minor')):
        logger.error(
            '[WisoPay Webhook] Amount mismatch for order %s: got %s, expected %s',
            order.order_number, data.get('amount_minor'), order.total_amount,
        )
        return JsonResponse({'status': 'ignored', 'message': 'Amount mismatch'}, status=200)

    # Ulinzi wa ziada: thibitisha na API kwamba malipo ni COMPLETED kweli,
    # na kwamba kiasi na kumbukumbu vinalingana na oda yetu.
    if getattr(settings, 'WISOPAY_API_KEY', '').strip() and payment_id:
        result = WisoPayGateway().verify_payment(payment_id)
        if result.get('status') != 'paid':
            logger.warning(
                '[WisoPay Webhook] Malipo %s hayajathibitika (status=%s); oda %s haijabadilishwa.',
                payment_id, result.get('status'), order.order_number,
            )
            return JsonResponse({'status': 'pending', 'message': 'Payment not confirmed yet'}, status=200)

        payment = result.get('raw_data') or {}
        merchant_reference = payment.get('merchantReference')
        if merchant_reference and merchant_reference != order.order_number:
            logger.error(
                '[WisoPay Webhook] Reference mismatch: payment %s is for %s, order %s',
                payment_id, merchant_reference, order.order_number,
            )
            return JsonResponse({'status': 'ignored', 'message': 'Reference mismatch'}, status=200)
        if payment.get('amountMinor') is not None and not _amount_matches(order, payment.get('amountMinor')):
            logger.error(
                '[WisoPay Webhook] Amount mismatch for order %s: got %s, expected %s',
                order.order_number, payment.get('amountMinor'), order.total_amount,
            )
            return JsonResponse({'status': 'ignored', 'message': 'Amount mismatch'}, status=200)

    order, changed = confirm_order_payment(order.pk)
    if changed:
        logger.info('[WisoPay Webhook] Oda #%s imelipwa na kuthibitishwa.', order.order_number)
    return JsonResponse({'status': 'success', 'order': order.order_number, 'paid': True})
