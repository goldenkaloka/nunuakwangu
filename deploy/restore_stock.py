"""Restore product stock to the values recorded in the migrated fixture."""
import json

from django.db import transaction

from apps.products.models import Product

FIXTURE = '/app/deploy/fixtures/initial_data_no_wallets.json'

with open(FIXTURE, encoding='utf-8') as handle:
    rows = json.load(handle)

changed = []
with transaction.atomic():
    for row in rows:
        if row['model'] != 'products.product':
            continue
        pk = row['pk']
        expected = row['fields']['stock']
        product = Product.objects.select_for_update().get(pk=pk)
        if product.stock != expected:
            changed.append((pk, product.stock, expected, product.name[:40]))
            product.stock = expected
            product.save(update_fields=['stock'])

for entry in changed:
    print('RESTORED', entry)
print('CHANGED', len(changed), 'TOTAL_STOCK', sum(Product.objects.values_list('stock', flat=True)))
