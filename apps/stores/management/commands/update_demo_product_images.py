from django.core.management.base import BaseCommand

from apps.stores.demo_images import DEMO_PRODUCT_IMAGES, load_demo_image
from apps.stores.models import Store


class Command(BaseCommand):
    help = 'Hubadilisha picha za mockup za bidhaa za maduka ya mfano na picha halisi zilizopangwa pamoja na mfumo.'

    def handle(self, *args, **options):
        for store_slug, images in DEMO_PRODUCT_IMAGES.items():
            store = Store.objects.filter(slug=store_slug).first()
            if not store:
                self.stdout.write(self.style.WARNING(f"! Duka '{store_slug}' halipo; limerukwa."))
                continue

            for product_slug, filename in images.items():
                product = store.products.filter(slug=product_slug).first()
                if not product:
                    self.stdout.write(self.style.WARNING(f"  - {store_slug}/{product_slug} haipo; imerukwa."))
                    continue

                old_name = product.main_image.name
                old_storage = product.main_image.storage
                product.main_image = load_demo_image(filename)
                product.save(update_fields=['main_image', 'updated_at'])
                if old_name and old_name != product.main_image.name:
                    old_storage.delete(old_name)

                self.stdout.write(self.style.SUCCESS(f"  OK {store_slug}/{product_slug} -> {product.main_image.name}"))

        self.stdout.write(self.style.SUCCESS("Picha za bidhaa za maduka ya mfano zimebadilishwa."))
