import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.orders.models import Order
from .tasks import (
    task_send_order_created_notifications,
    task_deduct_inventory,
    task_send_payment_confirmed_notification,
)

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Order)
def order_post_save_event_dispatcher(sender, instance, created, **kwargs):
    """
    Event dispatcher: Listens to Order changes and emits async events to Celery.
    """
    if created:
        logger.info(f"[EVENT EMITTED] order.created -> Order #{instance.order_number}")
        # 1. Trigger Async SMS Notifications
        try:
            task_send_order_created_notifications.delay(instance.id)
        except Exception as e:
            # Fallback if Celery worker is offline during local dev
            logger.warning(f"Celery queue error (running fallback): {e}")
            try:
                task_send_order_created_notifications(instance.id)
            except Exception:
                pass

        # 2. Trigger Async Stock Deduction
        try:
            task_deduct_inventory.delay(instance.id)
        except Exception as e:
            try:
                task_deduct_inventory(instance.id)
            except Exception:
                pass
    else:
        # Check if payment status transitioned to 'paid'
        if instance.payment_status == 'paid':
            logger.info(f"[EVENT EMITTED] payment.confirmed -> Order #{instance.order_number}")
            try:
                task_send_payment_confirmed_notification.delay(instance.id)
            except Exception:
                try:
                    task_send_payment_confirmed_notification(instance.id)
                except Exception:
                    pass
