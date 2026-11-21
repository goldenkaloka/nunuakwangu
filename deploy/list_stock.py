from apps.products.models import Product

for p in Product.objects.order_by('pk'):
    print('PROD', p.pk, p.stock, p.name[:45])
