import logging

from celery import shared_task
from django.conf import settings

from apps.gateways.sms import get_sms_gateway
from apps.orders.models import Order

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def task_send_order_created_notifications(self, order_id):
    """
    EDA Worker: Sends SMS notifications asynchronously to both Buyer & Seller
    without slowing down or blocking the user's checkout response.
    """
    try:
        order = Order.objects.select_related('store').get(id=order_id)
        if not settings.SMS_OPERATIONAL_ENABLED:
            logger.info("Operational SMS disabled; skipping order #%s notifications.", order.order_number)
            return {"status": "disabled", "order_id": order_id}
        store = order.store
        sms_gateway = get_sms_gateway()

        # 1. SMS to Customer
        customer_msg = (
            f"Habari {order.customer_name}, oda yako #{order.order_number} "
            f"ya TZS {order.total_amount:,.0f} imepokewa na duka la '{store.name}'. "
            f"Asante kwa kununua nasi!"
        )
        sms_gateway.send_sms(order.customer_phone, customer_msg)

        # 2. SMS to Seller/Merchant
        seller_phone = store.whatsapp_number or (store.owner.phone_number if hasattr(store.owner, 'phone_number') else '')
        if seller_phone:
            seller_msg = (
                f"Hongera {store.name}! Una ODA MPYA #{order.order_number} "
                f"kutoka kwa {order.customer_name} (TZS {order.total_amount:,.0f}). "
                f"Fungua dashboard yako kuthibitisha."
            )
            sms_gateway.send_sms(seller_phone, seller_msg)

        logger.info(f"Order #{order.order_number} SMS notifications sent successfully.")
        return {"status": "success", "order_id": order_id}

    except Exception as exc:
        logger.error(f"Error sending order notifications for #{order_id}: {exc}")
        raise self.retry(exc=exc)

@shared_task(bind=True, max_retries=3)
def task_deduct_inventory(self, order_id):
    """
    EDA Worker: Safely deducts inventory levels for each product in the order.
    """
    try:
        order = Order.objects.prefetch_related('items__product').get(id=order_id)
        for item in order.items.all():
            if item.product:
                product = item.product
                if product.stock >= item.quantity:
                    product.stock -= item.quantity
                else:
                    product.stock = 0
                product.save(update_fields=['stock'])
                logger.info(f"Updated stock for '{product.name}': remaining {product.stock}")
        return {"status": "stock_updated", "order_id": order_id}
    except Exception as exc:
        logger.error(f"Error updating inventory for order #{order_id}: {exc}")
        raise self.retry(exc=exc)

@shared_task(bind=True, max_retries=3)
def task_send_payment_confirmed_notification(self, order_id):
    """
    EDA Worker: Sends payment confirmation SMS once payment webhook triggers.
    """
    try:
        order = Order.objects.select_related('store').get(id=order_id)
        if not settings.SMS_OPERATIONAL_ENABLED:
            logger.info("Operational SMS disabled; skipping payment SMS for order #%s.", order.order_number)
            return {"status": "disabled", "order_id": order_id}
        sms_gateway = get_sms_gateway()
        otp_part = (
            f" Namba yako ya siri (OTP) ya kuthibitisha kupokea mzigo ni: {order.delivery_otp}. "
            f"Mpe muuzaji OTP hii tu ukishapokea mzigo wako."
            if order.delivery_otp else ""
        )
        msg = (
            f"Habari {order.customer_name}, malipo ya TZS {order.total_amount:,.0f} "
            f"kwa oda #{order.order_number} yamepokelewa kikamilifu. "
            f"Duka la '{order.store.name}' linatayarisha mzigo wako!{otp_part}"
        )
        result = sms_gateway.send_sms(order.customer_phone, msg)
        if result.get('status') != 'success':
            raise RuntimeError(f"Payment SMS not delivered: {result}")
        return {"status": "payment_sms_sent", "order_id": order_id}
    except Exception as exc:
        logger.error(f"Error sending payment confirmed SMS for #{order_id}: {exc}")
        raise self.retry(exc=exc)
