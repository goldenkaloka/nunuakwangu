from django.core.management.base import BaseCommand

from apps.products.models import Product, ProductImage
from apps.stores.models import Banner, Store
from nunua_kwangu.imaging import to_webp

# (model, image field) pairs that should be WebP in storage.
TARGETS = (
    (Store, 'logo'),
    (Banner, 'image'),
    (Product, 'main_image'),
    (ProductImage, 'image'),
)


class Command(BaseCommand):
    help = 'Convert already-uploaded JPEG/PNG media to compressed WebP in place.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Report what would be converted without changing storage or the database.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        converted = 0
        skipped = 0
        failed = 0

        for model, field_name in TARGETS:
            label = f'{model.__name__}.{field_name}'
            for obj in model.objects.all().iterator():
                field = getattr(obj, field_name)
                if not field or not field.name:
                    continue
                if field.name.lower().endswith('.webp'):
                    skipped += 1
                    continue

                old_name = field.name
                optimized = to_webp(field)
                if not optimized:
                    failed += 1
                    self.stderr.write(f'could not read {label} pk={obj.pk}: {old_name}')
                    continue

                if dry_run:
                    self.stdout.write(f'would convert {label} pk={obj.pk}: {old_name} -> {optimized.name}')
                    converted += 1
                    continue

                field.save(optimized.name, optimized, save=False)
                obj.save(update_fields=[field_name])

                if old_name != field.name:
                    try:
                        field.storage.delete(old_name)
                    except Exception:
                        pass

                converted += 1
                self.stdout.write(f'converted {label} pk={obj.pk}: {old_name} -> {field.name}')

        verb = 'would convert' if dry_run else 'converted'
        self.stdout.write(
            self.style.SUCCESS(
                f'WebP pass complete: {verb} {converted}, already WebP {skipped}, failed {failed}.'
            )
        )
