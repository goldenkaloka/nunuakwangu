import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def task_process_scheduled_payouts():
    """
    Tuma malipo ya wauzaji wote wenye salio linalofikia kiwango cha chini.

    Celery beat huiita saa 6:00 mchana na 6:00 usiku (Africa/Dar_es_Salaam).
    """
    from apps.orders.services import settle_all_pending_payouts

    result = settle_all_pending_payouts()
    logger.info(
        '[Payout] Scheduled batch: payouts=%s net=%s skipped=%s',
        result['total_payouts'],
        result['total_net'],
        len(result['skipped']),
    )
    return {
        'ran_at': timezone.now().isoformat(),
        'payouts': result['total_payouts'],
        'total_net': str(result['total_net']),
        'skipped': len(result['skipped']),
    }
