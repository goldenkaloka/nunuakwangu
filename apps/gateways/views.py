import json
import logging
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from apps.orders.models import Order
from apps.orders.services import credit_order_to_wallet

logger = logging.getLogger(__name__)

@csrf_exempt
def malipopay_webhook(request):
    """
    Webhook ya kupokea taarifa za moja kwa moja (real-time callbacks)
    kutoka MalipoPay pale mteja anapokamilisha kuweka PIN ya malipo.
    """
    if request.method != 'POST':
        return HttpResponse("Method Not Allowed", status=405)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        logger.error(f"[MalipoPay Webhook] Invalid JSON payload: {e}")
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)

    logger.info(f"[MalipoPay Webhook Received]: {payload}")

    data = payload.get('data', payload)
    reference = data.get('reference') or data.get('order_number') or payload.get('reference')
    status = str(data.get('status', payload.get('status', ''))).upper()

    if not reference:
        return JsonResponse({'status': 'ignored', 'message': 'Reference missing'}, status=200)

    # Ikiwa muamala umekamilika (SUCCESS / PAID / COMPLETED)
    if status in ['SUCCESS', 'PAID', 'COMPLETED']:
        order = Order.objects.filter(order_number=reference).first() or \
                Order.objects.filter(payment_reference=reference).first()

        if order and order.payment_status != 'paid':
            order.payment_status = 'paid'
            order.status = 'confirmed'
            order.save(update_fields=['payment_status', 'status', 'updated_at'])

            # 1. Kata tozo ya 1.5% na ingiza 98.5% kwenye Waleti ya Muuzaji
            try:
                credit_order_to_wallet(order)
            except Exception as e:
                logger.error(f"[MalipoPay Webhook Wallet Error]: {e}")

            # 2. Punguza bidhaa zilizopo stoo (Inventory deduction)
            for item in order.items.all():
                if item.product:
                    item.product.stock = max(0, item.product.stock - item.quantity)
                    item.product.save(update_fields=['stock'])

            # 3. Tuma ujumbe mfupi wa SMS kwa mteja na muuzaji
            try:
                from apps.events.tasks import task_send_payment_confirmed_notification
                task_send_payment_confirmed_notification.delay(order.id)
            except Exception:
                pass

            logger.info(f"[MalipoPay Webhook] Oda #{order.order_number} imelipwa na kuthibitishwa kikamilifu!")
            return JsonResponse({'status': 'success', 'order': order.order_number, 'paid': True})

    return JsonResponse({'status': 'received', 'reference': reference, 'status_code': status})
