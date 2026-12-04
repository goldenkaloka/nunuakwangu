import csv
import io
import logging
import secrets
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from apps.products.models import Product

from .models import MAX_OTP_ATTEMPTS, Order, Payout, Wallet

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
        logger.warning(
            "Celery unavailable; sending payment confirmation SMS synchronously for order %s",
            order_id,
        )
        try:
            from apps.events.tasks import task_send_payment_confirmed_notification
            task_send_payment_confirmed_notification(order_id)
        except Exception:
            logger.exception("Could not send payment confirmation SMS for order %s", order_id)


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
        order.is_protected = True
        update_fields = ['payment_status', 'status', 'is_protected', 'updated_at']
        if not order.delivery_otp:
            order.generate_delivery_otp()
            update_fields.extend([
                'delivery_otp', 'delivery_otp_sent_at', 'delivery_otp_attempts',
            ])
        order.save(update_fields=update_fields)

        credit_order_to_wallet(order)
        deduct_order_stock(order)
        confirmed_id = order.pk

    transaction.on_commit(lambda: _queue_payment_confirmed(confirmed_id))
    return order, True

def payout_eligible_orders(store, now=None):
    """Oda zilizolipwa ambazo zinaweza kupelekwa kwenye malipo ya muuzaji."""
    return store.orders.filter(payment_status='paid', is_settled=False).filter(
        Q(is_protected=False) | Q(buyer_confirmed_at__isnull=False)
    )


def protected_held_orders(store):
    """Malipo yanayoshikiliwa chini ya Nunua Salama hadi OTP iingizwe."""
    return store.orders.filter(
        payment_status='paid',
        is_settled=False,
        is_protected=True,
        buyer_confirmed_at__isnull=True,
    )


def verify_order_delivery_otp(order_id, otp_code):
    """
    Muuzaji anaingiza OTP aliyopewa na mteja ili kuthibitisha mzigo umepokelewa
    na kufungua malipo yake.

    Returns (order, verified, error_message).
    """
    code = ''.join(ch for ch in str(otp_code or '') if ch.isdigit())
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        if order.status == 'cancelled':
            return order, False, 'Oda hii imeghairiwa.'
        if order.payment_status != 'paid':
            return order, False, 'Oda hii haijalipwa bado.'
        if order.buyer_confirmed_at is not None:
            return order, True, None
        if not order.delivery_otp:
            return order, False, 'Oda hii haina OTP ya uthibitisho.'
        if order.delivery_otp_attempts >= MAX_OTP_ATTEMPTS:
            return (
                order,
                False,
                'Majaribio ya OTP yamezidi kikomo. Wasiliana na Nunua Kwangu.',
            )
        if not code or not secrets.compare_digest(code, order.delivery_otp):
            order.delivery_otp_attempts += 1
            order.save(update_fields=['delivery_otp_attempts', 'updated_at'])
            remaining = MAX_OTP_ATTEMPTS - order.delivery_otp_attempts
            if remaining <= 0:
                return (
                    order,
                    False,
                    'OTP si sahihi. Majaribio yameisha; wasiliana na Nunua Kwangu.',
                )
            return (
                order,
                False,
                f'OTP si sahihi. Majaribio yaliyobaki: {remaining}.',
            )

        now = timezone.now()
        order.buyer_confirmed_at = now
        update_fields = ['buyer_confirmed_at', 'updated_at']
        if order.status != 'delivered':
            order.status = 'delivered'
            order.delivered_at = order.delivered_at or now
            update_fields.extend(['status', 'delivered_at'])
        order.save(update_fields=update_fields)
        return order, True, None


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


def payout_minimum():
    """Kiwango cha chini cha kutoa (default TZS 30,000)."""
    return Decimal(str(getattr(settings, 'MIN_PAYOUT_TZS', '30000')))


def payout_available_balance(store):
    """Kiasi halisi (baada ya tozo) kinachoweza kutolewa sasa."""
    total = payout_eligible_orders(store).aggregate(total=Sum('seller_amount'))['total']
    return total or Decimal('0.00')


def pending_payout_for_store(store):
    """Malipo ambayo bado hayajakamilika kwa duka hili."""
    return Payout.objects.filter(
        store=store, status__in=['pending', 'processing']
    ).order_by('-created_at').first()


def settle_store_payout(store, force=False):
    """
    Hufanya uhamishaji wa fedha za mauzo kwenda kwenye pochi ya simu ya muuzaji.

    - Kiwango cha chini: settings.MIN_PAYOUT_TZS (default TZS 30,000).
    - Oda zinawekwa `is_settled=True` tu baada ya gateway kukubali malipo.
    - Gateway ikikataa, oda zinabaki wazi ili zilipwe tena baadaye.
    - Oda za Nunua Salama zinazoshikiliwa hazilipwi hadi muuzaji aingize OTP.
    """
    minimum = payout_minimum()
    unsettled_orders = list(payout_eligible_orders(store))

    if not unsettled_orders:
        if protected_held_orders(store).exists():
            return None, (
                "Malipo ya oda zilizolindwa yanasubiri OTP ya uthibitisho kutoka kwa mteja. "
                "Ingiza OTP kwenye oda husika ili kufungua pesa zako."
            )
        return None, "Hakuna mauzo yanayosubiri kulipwa kwa sasa."

    net_amount = sum((o.seller_amount for o in unsettled_orders), Decimal('0.00'))

    if net_amount < minimum and not force:
        return None, (
            f"Kiwango cha chini cha kutoa ni TZS {minimum:,.0f}. "
            f"Una TZS {net_amount:,.0f} inayoweza kutolewa kwa sasa; "
            "salio litaendelea kukusanywa na litatumwa kiotomatiki saa 6:00 mchana "
            "au 12:00 jioni likifika kiwango."
        )

    existing = pending_payout_for_store(store)
    if existing and not force:
        return None, (
            f"Malipo ya TZS {existing.net_amount:,.0f} ({existing.payout_reference}) "
            "bado yanasubiri kukamilika. Subiri hadi yamalizike."
        )

    gross_amount = sum((o.total_amount for o in unsettled_orders), Decimal('0.00'))
    platform_fee = sum((o.platform_fee for o in unsettled_orders), Decimal('0.00'))

    # Sasa tunatumia namba ya simu ya muuzaji (hakuna Lipa Namba).
    account_number = (
        store.whatsapp_number or store.phone_number or store.lipa_namba_number or ''
    ).strip()
    recipient_name = store.lipa_namba_name or store.name

    payout = Payout.objects.create(
        store=store,
        gross_amount=gross_amount,
        platform_fee=platform_fee,
        net_amount=net_amount,
        channel='Mobile Money (WisoPay)' if account_number else 'Simu',
        account_number=account_number or 'Bila Namba',
        recipient_name=recipient_name,
        status='pending',
        notes=(
            f"Malipo ya mauzo kwa oda {len(unsettled_orders)} zilizokamilika."
        ),
    )
    payout.orders.set(unsettled_orders)

    gateway_result = {'status': 'completed', 'message': 'Malipo ya majaribio yamekamilika.'}
    try:
        from apps.gateways.payments import get_payment_gateway
        gw = get_payment_gateway()
        if hasattr(gw, 'disburse_payout'):
            gateway_result = gw.disburse_payout(payout) or gateway_result
    except Exception as exc:
        logger.exception('Payout %s: hitilafu ya gateway', payout.payout_reference)
        gateway_result = {'status': 'failed', 'message': str(exc)}

    status = str(gateway_result.get('status') or 'pending').lower()
    message = str(gateway_result.get('message') or '')

    if status in ('completed', 'processing'):
        completed = status == 'completed'
        payout.status = 'completed' if completed else 'processing'
        if completed:
            payout.processed_at = timezone.now()
        payout.save(update_fields=['status', 'processed_at'])

        with transaction.atomic():
            Order.objects.filter(pk__in=[o.pk for o in unsettled_orders]).update(
                is_settled=True, updated_at=timezone.now()
            )
            wallet = Wallet.objects.select_for_update().get_or_create(store=store)[0]
            wallet.total_withdrawn += net_amount
            wallet.pending_balance = max(Decimal('0.00'), wallet.pending_balance - net_amount)
            wallet.save(update_fields=['total_withdrawn', 'pending_balance', 'updated_at'])

        return payout, None

    payout.status = 'failed' if status == 'failed' else 'pending'
    if message:
        payout.notes = f"{payout.notes}\nGateway: {message}".strip()
    payout.save(update_fields=['status', 'notes'])

    if status == 'failed':
        return None, f"Malipo hayakufanikiwa: {message or 'jaribu tena baadaye.'}"

    return None, message or (
        "Malipo yanasubiri uthibitisho wa mkono kwa sababu gateway haijakamilika."
    )


def fail_store_payout(payout, reason=''):
    """
    Hurejesha oda na salio la muuzaji baada ya payout kushindikana au kurudishwa.

    Inatumika kwenye webhook ya payout.failed / payout.reversed ili oda
    zilizokuwa zimefungwa zilipwe tena.
    """
    with transaction.atomic():
        payout = Payout.objects.select_for_update().get(pk=payout.pk)
        if payout.status not in ('processing', 'completed'):
            return payout

        settled_orders = list(payout.orders.all())
        if settled_orders:
            Order.objects.filter(pk__in=[o.pk for o in settled_orders]).update(
                is_settled=False, updated_at=timezone.now()
            )
            wallet, _ = Wallet.objects.select_for_update().get_or_create(store=payout.store)
            wallet.total_withdrawn = max(
                Decimal('0.00'), wallet.total_withdrawn - payout.net_amount
            )
            wallet.pending_balance += payout.net_amount
            wallet.save(update_fields=['total_withdrawn', 'pending_balance', 'updated_at'])

        payout.status = 'failed'
        payout.processed_at = timezone.now()
        if reason:
            payout.notes = f"{payout.notes}\n[FAILED] {reason}".strip()
        payout.save(update_fields=['status', 'processed_at', 'notes'])
        return payout


def settle_all_pending_payouts():
    """
    Hupitia maduka yote yenye salio linalofikia kiwango cha chini
    na kutuma malipo (automatic payout batch).
    """
    from apps.stores.models import Store

    minimum = payout_minimum()
    results = []
    skipped = []
    total_gross = Decimal('0.00')
    total_fees = Decimal('0.00')
    total_net = Decimal('0.00')

    for store in Store.objects.filter(is_active=True):
        available = payout_available_balance(store)
        if available < minimum:
            if available > Decimal('0.00'):
                skipped.append({
                    'store': store,
                    'available': available,
                    'reason': f'Chini ya kiwango cha TZS {minimum:,.0f}',
                })
            continue

        payout, err = settle_store_payout(store)
        if payout:
            results.append(payout)
            total_gross += payout.gross_amount
            total_fees += payout.platform_fee
            total_net += payout.net_amount
        elif err:
            skipped.append({'store': store, 'available': available, 'reason': err})

    return {
        'total_payouts': len(results),
        'total_gross': total_gross,
        'total_fees': total_fees,
        'total_net': total_net,
        'payouts': results,
        'skipped': skipped,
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
