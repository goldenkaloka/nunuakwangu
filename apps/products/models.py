from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.stores.models import Store
from nunua_kwangu.imaging import to_webp


class Category(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=60, verbose_name="Jina la Kategoria")
    slug = models.SlugField(max_length=70)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        unique_together = ('store', 'slug')

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or 'kategoria'
            slug = base_slug
            counter = 1
            while Category.objects.filter(store=self.store, slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.store.name})"

class Product(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='products')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products', verbose_name="Kategoria")
    name = models.CharField(max_length=150, verbose_name="Jina la Bidhaa")
    slug = models.SlugField(max_length=160, blank=True)
    description = models.TextField(blank=True, verbose_name="Maelezo ya Bidhaa")
    price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Bei Halisi (TZS)")
    discount_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Bei ya Punguzo / Ofa (TZS)", help_text="Acha wazi kama hakuna ofa")
    stock = models.PositiveIntegerField(default=10, verbose_name="Idadi Iliyopo Stoo (Stock)")
    main_image = models.ImageField(upload_to='products/main/', verbose_name="Picha Kuu ya Bidhaa")
    is_active = models.BooleanField(default=True, verbose_name="Bidhaa Iko Hewani")
    is_featured = models.BooleanField(default=False, verbose_name="Iweke kwenye Bidhaa Pendwa")
    display_order = models.PositiveIntegerField(
        default=999,
        verbose_name="Nafasi ya Kuonekana",
        help_text="1 = anaonekana kwanza kwenye duka. Bidhaa zisizo na namba zinaonekana mwisho.",
    )
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-is_featured', '-created_at']

    def save(self, *args, **kwargs):
        # Picha mpya: ibadilishe kuwa WebP iliyobanwa (haraka, data ndogo)
        if self.main_image and not getattr(self.main_image, '_committed', True):
            optimized = to_webp(self.main_image)
            if optimized:
                self.main_image = optimized

        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(store=self.store, slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def final_price(self):
        if self.discount_price and self.discount_price < self.price:
            return self.discount_price
        return self.price

    @property
    def has_discount(self):
        return bool(self.discount_price and self.discount_price < self.price)

    @property
    def discount_percent(self):
        if self.has_discount and self.price > 0:
            diff = self.price - self.discount_price
            return int((diff / self.price) * 100)
        return 0

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def share_code(self):
        return f"NK{self.pk}"

    def get_absolute_url(self):
        return reverse(
            'storefront:product_detail',
            args=[self.store.slug, self.slug],
        )

    def __str__(self):
        return f"{self.name} - {self.store.name} (TZS {self.final_price:,.0f})"

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='gallery_images')
    image = models.ImageField(upload_to='products/gallery/')
    caption = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Picha za gallery pia hubadilishwa kuwa WebP iliyobanwa.
        if self.image and not getattr(self.image, '_committed', True):
            optimized = to_webp(self.image)
            if optimized:
                self.image = optimized
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Picha ya {self.product.name}"
