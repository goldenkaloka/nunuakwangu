from decimal import Decimal

from django.contrib.auth import get_user_model

from apps.orders.models import Order, Wallet
from apps.products.models import Product
from apps.stores.models import Store

print('DATA', {
    'users': get_user_model().objects.count(),
    'stores': Store.objects.count(),
    'products': Product.objects.count(),
    'orders': Order.objects.count(),
    'wallets': Wallet.objects.count(),
    'stock_sum': sum(Product.objects.values_list('stock', flat=True)),
    'order_total': str(sum((o.total_amount for o in Order.objects.all()), Decimal('0'))),
    'wallet_pending': str(sum((w.pending_balance for w in Wallet.objects.all()), Decimal('0'))),
})
