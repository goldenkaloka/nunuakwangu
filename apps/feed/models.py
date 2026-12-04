from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.products.models import Product
from apps.stores.models import Store
from nunua_kwangu.imaging import to_webp


class Post(models.Model):
    """
    Post ya bidhaa — kitengo cha msingi cha feed.

    Kila post inaweza kuwa na media (picha/video) na bidhaa moja au zaidi.
    Inaonekana kwenye feed ya web ikiwa `is_published=True` na duka liko hai.
    """

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='posts')
    caption = models.TextField(blank=True, verbose_name="Maelezo ya Post")
    is_published = models.BooleanField(default=True, verbose_name="Imechapishwa")
    is_auto = models.BooleanField(
        default=False,
        verbose_name="Imeundwa na mfumo",
        help_text="Post iliyoundwa moja kwa moja kutoka kwa bidhaa mpya.",
    )
    views_count = models.PositiveIntegerField(default=0, verbose_name="Waliotazama")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_published', '-created_at']),
            models.Index(fields=['store', '-created_at']),
        ]

    def __str__(self):
        return f"Post #{self.pk} — {self.store.name}"

    def get_absolute_url(self):
        return reverse('feed:post_detail', args=[self.pk])

    @property
    def primary_media(self):
        media = list(self.media.all())
        return media[0] if media else None

    @property
    def primary_product(self):
        # `post_products` is prefetched with `select_related('product')` in the
        # feed querysets; iterating the cached manager avoids an extra query.
        link = next(iter(self.post_products.all()), None)
        return link.product if link else None

    @property
    def price(self):
        product = self.primary_product
        return product.final_price if product else None

    @property
    def is_shoppable(self):
        return self.post_products.exists()


class PostMedia(models.Model):
    MEDIA_TYPES = [
        ('image', 'Picha'),
        ('video', 'Video'),
    ]

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='media')
    image = models.ImageField(upload_to='posts/', blank=True, null=True, verbose_name="Picha")
    video = models.FileField(upload_to='posts/videos/', blank=True, null=True, verbose_name="Video")
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPES, default='image')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'pk']

    def __str__(self):
        return f"{self.media_type} ya post #{self.post_id}"

    def save(self, *args, **kwargs):
        if self.image and not getattr(self.image, '_committed', True):
            optimized = to_webp(self.image)
            if optimized:
                self.image = optimized
        super().save(*args, **kwargs)


class PostProduct(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='post_products')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='post_links')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'pk']
        unique_together = ('post', 'product')

    def __str__(self):
        return f"Post #{self.post_id} → {self.product.name}"


class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('post', 'user')

    def __str__(self):
        return f"Like ya {self.user} kwenye post #{self.post_id}"


class Save(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='saves')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_saves')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('post', 'user')

    def __str__(self):
        return f"Save ya {self.user} kwenye post #{self.post_id}"


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_comments')
    body = models.TextField(max_length=500, verbose_name="Maoni")
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Maoni ya {self.user} kwenye post #{self.post_id}"


class Follow(models.Model):
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='store_follows'
    )
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('follower', 'store')

    def __str__(self):
        return f"{self.follower} anafuata {self.store.name}"
