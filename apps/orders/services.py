import csv
import io
from decimal import Decimal
from django.utils import timezone
from .models import Order, Wallet, Payout, PLATFORM_FEE_RATE

def credit_order_to_wallet(order):
    """
    Huhesabu tozo ya asilimia 1.5% ya Nunua Kwangu na kuingiza
    kiasi halisi (98.5%) kwenye waleti ya muuzaji inayosubiri malipo ya jioni.
    """
    if not order.seller_amount or order.seller_amount == Decimal('0.00'):
        order.calculate_splits()
        order.save(update_fields=['platform_fee', 'seller_amount'])

    wallet, _ = Wallet.objects.get_or_create(store=order.store)
    net, fee = wallet.credit_order(order)
    return net, fee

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
