import csv
import io
import logging
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.products.models import Product

from .models import PROTECTION_WINDOW_HOURS, Order, Payout, Wallet

logger = logging.getLogger(__name__)


def credit_order_to_wallet(order):
    """
    Huhesabu tozo ya asilimia 1.5% ya Nunua Kwangu na kuingiza
    kiasi halisi (98.5%) kwenye waleti ya muuzaji inayosubiri malipo ya jioni.

    Hutumia F() expressions ili webhook mbili zinazokuja kwa wakati mmoja
    zisipoteze salio (lost update).
    """
    if not order.seller_amount or order.seller_amount == Decimal('0.00'):
        order.calculate_splits()
        order.save(update_fields=['platform_fee', 'seller_amount'])

    wallet, _ = Wallet.objects.get_or_create(store=order.store)
    Wallet.objects.filter(pk=wallet.pk).update(
        pending_balance=F('pending_balance') + order.seller_amount,
        total_platform_fees=F('total_platform_fees') + order.platform_fee,
    )
    return order.seller_amount, order.platform_fee


def deduct_order_stock(order):
    """
    Hupunguza stoo kwa njia ya atomic: haiwezi kurudi chini ya sifuri
    hata kama oda mbili zililipwa kwa wakati mmoja.
    """
    for item in order.items.select_related('product'):
        if not item.product_id:
            continue
        updated = Product.objects.filter(
            pk=item.product_id, stock__gte=item.quantity
        ).update(stock=F('stock') - item.quantity)
        if not updated:
            Product.objects.filter(pk=item.product_id).update(stock=0)
            logger.warning(
                "Stock underflow for product %s on order %s",
                item.product_id, order.order_number,
            )


def _queue_payment_confirmed(order_id):
    try:
        from apps.events.tasks import task_send_payment_confirmed_notification
        task_send_payment_confirmed_notification.delay(order_id)
    except Exception:
        logger.exception("Could not queue payment confirmation SMS for order %s", order_id)


def confirm_order_payment(order_id):
    """
    Hubadilisha oda kuwa 'paid' mara moja tu, ikiwa na lock ya row.

    Gateways hurudia webhook zao; lock + check ya payment_status inazuia
    malipo kuwekwa wallet mara mbili na stoo kupunguzwa mara mbili.

    Returns (order, changed).
    """
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        if order.payment_status == 'paid':
            return order, False

        order.payment_status = 'paid'
        order.status = 'confirmed'
        order.is_protected = order.payment_method == 'mobile_money'
        order.save(update_fields=[
            'payment_status', 'status', 'is_protected', 'updated_at',
        ])

        credit_order_to_wallet(order)
        deduct_order_stock(order)
        confirmed_id = order.pk

    transaction.on_commit(lambda: _queue_payment_confirmed(confirmed_id))
    return order, True

def _release_expired_holds(store, now=None):
    """
    Oda zilizolindwa zilizowasilishwa na kupita dirisha la saa 48
    huthibitishwa kiotomatiki ili muuzaji alipwe.
    """
    now = now or timezone.now()
    cutoff = now - timedelta(hours=PROTECTION_WINDOW_HOURS)
    return store.orders.filter(
        payment_status='paid',
        is_settled=False,
        is_protected=True,
        buyer_confirmed_at__isnull=True,
        delivered_at__isnull=False,
        delivered_at__lte=cutoff,
    ).update(buyer_confirmed_at=now, auto_confirmed=True, updated_at=now)


def payout_eligible_orders(store, now=None):
    """Oda zilizolipwa ambazo zinaweza kupelekwa kwenye malipo ya muuzaji."""
    now = now or timezone.now()
    cutoff = now - timedelta(hours=PROTECTION_WINDOW_HOURS)
    return store.orders.filter(payment_status='paid', is_settled=False).filter(
        Q(is_protected=False)
        | Q(buyer_confirmed_at__isnull=False)
        | Q(delivered_at__isnull=False, delivered_at__lte=cutoff)
    )


def protected_held_orders(store):
    """Malipo yanayoshikiliwa chini ya Nunua Salama."""
    return store.orders.filter(
        payment_status='paid',
        is_settled=False,
        is_protected=True,
        buyer_confirmed_at__isnull=True,
    ).filter(Q(delivered_at__isnull=True) | Q(delivered_at__gt=timezone.now() - timedelta(hours=PROTECTION_WINDOW_HOURS)))


def confirm_order_receipt(order_id, automatic=False):
    """Mteja (au mfumo baada ya muda) anathibitisha kuwa mzigo umepokelewa."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        if not order.is_protected:
            raise ValueError("Oda hii haiko chini ya ulinzi wa malipo.")
        if order.payment_status != 'paid':
            raise ValueError("Malipo ya oda hii hayajakamilika.")
        if order.buyer_confirmed_at:
            return order, False
        if not order.delivered_at:
            raise ValueError("Muuzaji hajawasilisha oda bado.")
        order.buyer_confirmed_at = timezone.now()
        order.auto_confirmed = automatic
        order.save(update_fields=['buyer_confirmed_at', 'auto_confirmed', 'updated_at'])
        return order, True


def refund_protected_order(order_id, reason=''):
    """
    Admin anarudisha malipo ya oda iliyolindwa kabla ya malipo ya muuzaji.
    Salio la muuzaji hupunguzwa ili fedha zisilipe mara mbili.
    """
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        if not order.is_protected:
            raise ValueError("Oda hii haiko chini ya ulinzi wa malipo.")
        if order.payment_status != 'paid':
            raise ValueError("Malipo ya oda hii hayajakamilika au yamesharudishwa.")
        if order.is_settled:
            raise ValueError("Malipo ya oda hii tayari yameshalipwa kwa muuzaji; rejesha kwa mkono.")

        wallet, _ = Wallet.objects.select_for_update().get_or_create(store=order.store)
        wallet.pending_balance = max(Decimal('0.00'), wallet.pending_balance - order.seller_amount)
        wallet.total_platform_fees = max(Decimal('0.00'), wallet.total_platform_fees - order.platform_fee)
        wallet.save(update_fields=['pending_balance', 'total_platform_fees', 'updated_at'])

        order.payment_status = 'refunded'
        order.status = 'cancelled'
        order.is_settled = True
        order.refunded_at = timezone.now()
        if reason:
            order.notes = f"{order.notes}\n[REFUND] {reason}".strip()
        order.save(update_fields=[
            'payment_status', 'status', 'is_settled', 'refunded_at', 'notes', 'updated_at',
        ])
        return order


def settle_store_payout(store):
    """
    Hufanya uhamishaji wa fedha za mauzo ya siku (daily settlement)
    kwa duka husika kwenda kwenye Lipa Namba au namba ya simu ya muuzaji.

    Oda za Nunua Salama zinazoshikiliwa hazilipwi hadi mteja athibitishe
    kupokea au dirisha la saa 48 liishe.
    """
    _release_expired_holds(store)
    wallet, _ = Wallet.objects.get_or_create(store=store)
    unsettled_orders = payout_eligible_orders(store)

    if not unsettled_orders.exists():
        if protected_held_orders(store).exists():
            return None, (
                "Malipo ya oda zilizolindwa yanasubiri mteja kuthibitisha kupokea. "
                "Yatatumwa baada ya uthibitisho au saa 48 baada ya kuwasilishwa."
            )
        return None, "Hakuna mauzo yanayosubiri kulipwa kwa sasa."

    gross_amount = sum(o.total_amount for o in unsettled_orders)
    platform_fee = sum(o.platform_fee for o in unsettled_orders)
    net_amount = sum(o.seller_amount for o in unsettled_orders)

    channel = store.lipa_namba_type or "M-Pesa / Tigo Pesa Simu"
    account_number = store.lipa_namba_number or store.whatsapp_number or store.phone_number or "Bila Namba"
    recipient_name = store.lipa_namba_name or store.name

    payout = Payout.objects.create(
        store=store,
        gross_amount=gross_amount,
        platform_fee=platform_fee,
        net_amount=net_amount,
        channel=channel,
        account_number=account_number,
        recipient_name=recipient_name,
        status='completed',
        processed_at=timezone.now(),
        notes=f"Malipo ya jioni ya Nunua Kwangu kwa oda {unsettled_orders.count()} zilizokamilika."
    )

    if unsettled_orders.exists():
        payout.orders.set(unsettled_orders)
        unsettled_orders.update(is_settled=True)

    # Ikiwa gateway ni MalipoPay, anzisha disbursement kwenda namba ya muuzaji
    try:
        from apps.gateways.payments import get_payment_gateway
        gw = get_payment_gateway()
        if hasattr(gw, 'disburse_payout'):
            gw.disburse_payout(payout)
    except Exception:
        pass

    wallet.total_withdrawn += net_amount
    wallet.pending_balance = max(Decimal('0.00'), wallet.pending_balance - net_amount)
    wallet.save(update_fields=['total_withdrawn', 'pending_balance', 'updated_at'])

    return payout, None

def settle_all_pending_payouts():
    """
    Hupitia maduka yote yenye mauzo yanayosubiri malipo na kufanya
    malipo ya pamoja ya jioni (Bulk Settlement).
    """
    from apps.stores.models import Store

    results = []
    total_gross = Decimal('0.00')
    total_fees = Decimal('0.00')
    total_net = Decimal('0.00')

    stores = Store.objects.filter(is_active=True)
    for store in stores:
        has_unsettled = payout_eligible_orders(store).exists()

        if has_unsettled:
            payout, err = settle_store_payout(store)
            if payout:
                results.append(payout)
                total_gross += payout.gross_amount
                total_fees += payout.platform_fee
                total_net += payout.net_amount

    return {
        'total_payouts': len(results),
        'total_gross': total_gross,
        'total_fees': total_fees,
        'total_net': total_net,
        'payouts': results,
    }

def generate_bulk_payout_csv(payouts):
    """
    Hutengeneza faili la CSV la malipo ya pamoja kwa ajili ya kupakia
    kwenye benki au lango la Telco (Bulk Disbursement Batch).
    """
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Kumbukumbu ya Malipo',
        'Jina la Duka',
        'Njia ya Malipo',
        'Namba ya Kupokelea (Lipa/Simu)',
        'Jina la Mpokeaji',
        'Mauzo Ghafi (TZS)',
        'Tozo ya 1.5% (TZS)',
        'Kiasi Halisi (TZS)',
        'Tarehe ya Malipo',
        'Hadhi'
    ])

    for p in payouts:
        writer.writerow([
            p.payout_reference,
            p.store.name,
            p.channel,
            p.account_number,
            p.recipient_name,
            f"{p.gross_amount:.2f}",
            f"{p.platform_fee:.2f}",
            f"{p.net_amount:.2f}",
            p.created_at.strftime('%Y-%m-%d %H:%M'),
            p.get_status_display()
        ])

    return output.getvalue()
