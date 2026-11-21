import urllib.parse


def _whatsapp_number(raw_number):
    """Hubadilisha namba yoyote kuwa mtindo wa WhatsApp (255XXXXXXXXX)."""
    digits = "".join(filter(str.isdigit, str(raw_number or '')))
    if not digits:
        return ''
    if digits.startswith('0'):
        digits = '255' + digits[1:]
    elif digits.startswith('255'):
        pass
    elif len(digits) == 9:
        digits = '255' + digits
    return digits


def generate_whatsapp_order_link(order):
    """
    Generates a pre-formatted WhatsApp chat link with full order details
    that the buyer can send directly to the seller's WhatsApp number.
    """
    store = order.store
    seller_number = _whatsapp_number(store.whatsapp_number)
    if not seller_number:
        return None

    total = f"TZS {order.total_amount:,.0f}"

    items_text = "\n".join(
        f"• {item.quantity}x {item.product_name} — TZS {item.subtotal:,.0f}"
        for item in order.items.all()
    )

    message = (
        f"🛍️ *ODA #{order.order_number}*\n"
        f"👤 {order.customer_name}\n"
        f"📞 {order.customer_phone}\n"
        f"📍 {order.delivery_region}, {order.delivery_address}\n"
        f"-------------------------\n"
        f"{items_text}\n"
        f"-------------------------\n"
        f"💰 *Jumla:* {total}\n"
    )

    if order.notes:
        message += f"📝 {order.notes}\n"

    if order.payment_method == 'lipa_namba':
        target_number = store.lipa_namba_number or store.whatsapp_number
        target_name = store.lipa_namba_name or store.name
        if order.payment_status == 'paid':
            message += (
                f"\n✅ *Malipo:* Nimelipia {total} kwenye Lipa Namba {target_number} ({target_name}).\n"
                f"Tafadhali thibitisha na uanze kutuma mzigo wangu."
            )
        else:
            message += (
                f"\n💸 *Malipo:* Nitalipa {total} kwenye Lipa Namba {target_number} ({target_name}).\n"
                f"Tafadhali thibitisha namba ni sahihi kabla sijatuma."
            )
    elif order.payment_method == 'cash_on_delivery':
        message += f"\n🚚 *Malipo:* Nitalipa {total} nikipokea mzigo."
    else:
        message += f"\n💬 Nahitaji mwongozo wa malipo ya oda hii."

    return f"https://wa.me/{seller_number}?text={urllib.parse.quote(message)}"
