from apps.orders.models import Order, OrderItem
from apps.products.models import Product

for p in Product.objects.filter(pk__in=[1, 2]).order_by('pk'):
    print('PRODUCT', p.pk, p.stock, p.updated_at, p.name[:40])

for item in OrderItem.objects.filter(product_id__in=[1, 2]).select_related('order').order_by('order_id'):
    print('ITEM', item.order_id, item.order.order_number, item.product_id, item.quantity)
