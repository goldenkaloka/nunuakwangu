from django.core.management.base import BaseCommand

from apps.feed.models import Post, PostProduct
from apps.products.models import Product


class Command(BaseCommand):
    help = 'Create a feed post for every active product that does not have one yet.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show how many posts would be created without writing anything.',
        )

    def handle(self, *args, **options):
        products = (
            Product.objects.filter(is_active=True, store__is_active=True)
            .exclude(post_links__isnull=False)
            .select_related('store')
            .order_by('pk')
        )
        total = products.count()

        if options['dry_run']:
            self.stdout.write(f'Would create {total} feed post(s).')
            return

        created = 0
        for product in products.iterator():
            post = Post.objects.create(store=product.store, is_auto=True)
            PostProduct.objects.create(post=post, product=product)
            created += 1

        self.stdout.write(self.style.SUCCESS(f'Created {created} feed post(s).'))
