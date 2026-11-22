import csv
import io
import logging
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.products.models import Product

from .models import PLATFORM_FEE_RATE, Order, Payout, Wallet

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
        order.save(update_fields=['payment_status', 'status', 'updated_at'])

        credit_order_to_wallet(order)
        deduct_order_stock(order)
        confirmed_id = order.pk

    transaction.on_commit(lambda: _queue_payment_confirmed(confirmed_id))
    return order, True

def settle_store_payout(store):
    """
    Hufanya uhamishaji wa fedha za mauzo ya siku (daily settlement)
    kwa duka husika kwenda kwenye Lipa Namba au namba ya simu ya muuzaji.
    """
    wallet, _ = Wallet.objects.get_or_create(store=store)
    unsettled_orders = store.orders.filter(payment_status='paid', is_settled=False)

    if not unsettled_orders.exists() and wallet.pending_balance <= Decimal('0.00'):
        return None, "Hakuna mauzo yanayosubiri kulipwa kwa sasa."

    if unsettled_orders.exists():
        gross_amount = sum(o.total_amount for o in unsettled_orders)
        platform_fee = sum(o.platform_fee for o in unsettled_orders)
        net_amount = sum(o.seller_amount for o in unsettled_orders)
    else:
        net_amount = wallet.pending_balance
        gross_amount = (net_amount / (Decimal('1.00') - PLATFORM_FEE_RATE)).quantize(Decimal('0.01'))
        platform_fee = (gross_amount - net_amount).quantize(Decimal('0.01'))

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
        wallet, _ = Wallet.objects.get_or_create(store=store)
        has_unsettled = store.orders.filter(payment_status='paid', is_settled=False).exists()
        
        if has_unsettled or wallet.pending_balance > Decimal('0.00'):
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
