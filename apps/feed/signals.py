from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.products.models import Product

from .models import Post, PostProduct


@receiver(post_save, sender=Product)
def create_post_for_new_product(sender, instance, created, **kwargs):
    """Make every new product appear on the feed immediately.

    Sellers can later create richer posts from the Studio; this keeps the
    marketplace populated without requiring a second action.
    """
    if not created:
        return
    if PostProduct.objects.filter(product=instance).exists():
        return

    post = Post.objects.create(store=instance.store, is_auto=True)
    PostProduct.objects.create(post=post, product=instance)
