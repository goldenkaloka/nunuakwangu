import json

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db.models.signals import post_save

from apps.events.signals import order_post_save_event_dispatcher
from apps.orders.models import Order, Wallet
from apps.stores.models import Store

FIXTURE = '/app/deploy/fixtures/initial_data_no_wallets.json'
WALLETS = '/app/deploy/fixtures/wallets.json'

# Importing legacy orders must not queue SMS/stock tasks for 29 old orders.
post_save.disconnect(order_post_save_event_dispatcher, sender=Order)
try:
    call_command('loaddata', FIXTURE, verbosity=1)
finally:
    post_save.connect(order_post_save_event_dispatcher, sender=Order)

with open(WALLETS, encoding='utf-8') as handle:
    wallet_rows = json.load(handle)

for row in wallet_rows:
    wallet, _ = Wallet.objects.get_or_create(store_id=row['store'])
    wallet.pending_balance = row['pending_balance']
    wallet.total_withdrawn = row['total_withdrawn']
    wallet.total_platform_fees = row['total_platform_fees']
    wallet.save(update_fields=['pending_balance', 'total_withdrawn', 'total_platform_fees', 'updated_at'])

print(
    'IMPORT_OK',
    'users=', get_user_model().objects.count(),
    'stores=', Store.objects.count(),
    'orders=', Order.objects.count(),
    'wallets=', Wallet.objects.count(),
)
