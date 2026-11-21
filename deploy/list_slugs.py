from apps.products.models import Product
from apps.stores.models import Store

for s in Store.objects.all():
    print('STORE', s.pk, s.slug, s.owner.username)
for p in Product.objects.order_by('pk')[:6]:
    print('SLUG', p.slug, '|', p.name[:40])
