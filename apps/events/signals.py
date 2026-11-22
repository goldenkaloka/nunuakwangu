import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.orders.models import Order

from .tasks import task_send_order_created_notifications

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Order)
def order_post_save_event_dispatcher(sender, instance, created, **kwargs):
    """
    Event dispatcher: listens to new orders and emits the created event.

    Payment confirmation (wallet credit, stock deduction, confirmation SMS)
    is handled once by apps.orders.services.confirm_order_payment.
    """
    if not created:
        return

    logger.info(f"[EVENT EMITTED] order.created -> Order #{instance.order_number}")
    try:
        task_send_order_created_notifications.delay(instance.id)
    except Exception as e:
        # Fallback if Celery worker is offline during local dev
        logger.warning(f"Celery queue error (running fallback): {e}")
        try:
            task_send_order_created_notifications(instance.id)
        except Exception:
            pass
