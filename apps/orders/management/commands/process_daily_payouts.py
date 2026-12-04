from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.orders.services import generate_bulk_payout_csv, settle_all_pending_payouts, settle_store_payout
from apps.stores.models import Store


class Command(BaseCommand):
    help = (
        "Hufanya malipo ya mauzo kwa maduka yenye salio la kutosha "
        "(kiwango cha chini TZS 30,000; batch za saa 6:00 mchana na 6:00 usiku)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--store',
            type=str,
            help='Slug ya duka maalum unalotaka kulilipa pekee (mfano: juma-fashions)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Kagua tu bila kukata wala kuhamisha fedha',
        )
        parser.add_argument(
            '--export-csv',
            type=str,
            help='Njia ya kuhifadhi faili la CSV la malipo ya pamoja (mfano: payouts_today.csv)',
        )

    def handle(self, *args, **options):
        store_slug = options.get('store')
        dry_run = options.get('dry_run')
        export_csv_path = options.get('export_csv')

        self.stdout.write(self.style.MIGRATE_HEADING("=== Nunua Kwangu: Mfumo wa Malipo ya Jioni (1.5% Fee) ==="))

        if store_slug:
            try:
                store = Store.objects.get(slug=store_slug)
            except Store.DoesNotExist:
                self.stderr.write(self.style.ERROR(f"Duka lenye slug '{store_slug}' halikupatikana!"))
                return

            if dry_run:
                from apps.orders.models import Wallet
                wallet, _ = Wallet.objects.get_or_create(store=store)
                unsettled = store.orders.filter(payment_status='paid', is_settled=False)
                gross = sum(o.total_amount for o in unsettled)
                fee = sum(o.platform_fee for o in unsettled)
                net = sum(o.seller_amount for o in unsettled)
                self.stdout.write(self.style.WARNING(f"[DRY-RUN] Duka: {store.name}"))
                self.stdout.write(f"  - Oda zinazosubiri: {unsettled.count()}")
                self.stdout.write(f"  - Jumla ya Mauzo Ghafi: TZS {gross:,.2f}")
                self.stdout.write(f"  - Tozo ya Nunua Kwangu (1.5%): TZS {fee:,.2f}")
                self.stdout.write(f"  - Kiasi cha Kutumwa kwa Muuzaji (98.5%): TZS {net:,.2f}")
                self.stdout.write(
                    f"  - Namba ya Kupokelea: {store.whatsapp_number or store.phone_number}"
                )
                return

            payout, err = settle_store_payout(store)
            if err:
                self.stdout.write(self.style.WARNING(f"Duka: {store.name} -> {err}"))
            else:
                self.stdout.write(self.style.SUCCESS(
                    f"✓ Malipo Yametimia! Duka: {store.name} | Ref: {payout.payout_reference} | Net: TZS {payout.net_amount:,.2f} | Ada (1.5%): TZS {payout.platform_fee:,.2f} -> {payout.channel} ({payout.account_number})"
                ))
            return

        # Settle All
        if dry_run:
            from apps.orders.models import Wallet
            stores = Store.objects.filter(is_active=True)
            total_net = Decimal('0.00')
            total_fee = Decimal('0.00')
            count = 0
            for s in stores:
                wallet, _ = Wallet.objects.get_or_create(store=s)
                unsettled = s.orders.filter(payment_status='paid', is_settled=False)
                if unsettled.exists() or wallet.pending_balance > Decimal('0.00'):
                    count += 1
                    g = sum(o.total_amount for o in unsettled)
                    f = sum(o.platform_fee for o in unsettled)
                    n = sum(o.seller_amount for o in unsettled) or wallet.pending_balance
                    total_net += n
                    total_fee += f
                    self.stdout.write(f"• {s.name}: Mauzo Ghafi TZS {g:,.0f} | Tozo TZS {f:,.0f} | Muuzaji Atapata TZS {n:,.0f} -> {s.whatsapp_number or s.phone_number}")
            self.stdout.write(self.style.WARNING(f"\n[DRY-RUN JUMLA] Maduka: {count} | Jumla ya Kutuma: TZS {total_net:,.2f} | Tozo Zilizokusanywa (1.5%): TZS {total_fee:,.2f}"))
            return

        res = settle_all_pending_payouts()
        payouts = res['payouts']

        if res.get('skipped'):
            self.stdout.write(self.style.WARNING("\nMaduka yaliyosubiri (salio chini ya kiwango):"))
            for item in res['skipped']:
                self.stdout.write(
                    f"  • {item['store'].name}: TZS {item['available']:,.0f} — {item['reason']}"
                )

        if not payouts:
            self.stdout.write(self.style.NOTICE("Hakuna duka lililofikia kiwango cha kutoa."))
            return

        self.stdout.write(self.style.SUCCESS(f"\n✓ Imekamilika! Maduka {res['total_payouts']} yamelipwa kikamilifu:"))
        for p in payouts:
            self.stdout.write(
                f"  • {p.store.name} -> Net: TZS {p.net_amount:,.2f} (Tozo: TZS {p.platform_fee:,.2f}) kwenda {p.channel} ({p.account_number}) [{p.payout_reference}]"
            )

        self.stdout.write(self.style.MIGRATE_LABEL(
            f"\nJumla ya Mauzo: TZS {res['total_gross']:,.2f} | Tozo ya Mfumo (1.5%): TZS {res['total_fees']:,.2f} | Fedha Zilizotumwa: TZS {res['total_net']:,.2f}"
        ))

        if export_csv_path:
            csv_content = generate_bulk_payout_csv(payouts)
            with open(export_csv_path, 'w', encoding='utf-8') as f:
                f.write(csv_content)
            self.stdout.write(self.style.SUCCESS(f"✓ Faili la CSV limehifadhiwa: {export_csv_path}"))
