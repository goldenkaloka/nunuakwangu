import uuid

from django.conf import settings
from django.db import models
from django.utils.text import slugify


def _new_token():
    return uuid.uuid4().hex


class Restaurant(models.Model):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='restaurant'
    )
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    phone = models.CharField(max_length=20)
    region = models.CharField(max_length=60)
    address = models.CharField(max_length=200)
    image = models.ImageField(upload_to='restaurants/', blank=True)
    delivery_fee = models.PositiveIntegerField(default=2000)
    min_order = models.PositiveIntegerField(default=0)
    prep_time = models.PositiveIntegerField(default=30, help_text='Minutes')
    is_open = models.BooleanField(default=True)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_open', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:120] or 'mgahawa'
            slug = base
            n = 2
            while Restaurant.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{n}'
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)


class MenuCategory(models.Model):
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name='categories'
    )
    name = models.CharField(max_length=80)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'name']
        verbose_name_plural = 'menu categories'

    def __str__(self):
        return f'{self.restaurant.name} - {self.name}'


class MenuItem(models.Model):
    category = models.ForeignKey(
        MenuCategory, on_delete=models.CASCADE, related_name='items'
    )
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=240, blank=True)
    price = models.PositiveIntegerField(help_text='TZS')
    image = models.ImageField(upload_to='menu/', blank=True)
    is_available = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name

    @property
    def restaurant(self):
        return self.category.restaurant


class FoodOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        PREPARING = 'preparing', 'Preparing'
        ON_THE_WAY = 'on_the_way', 'On the way'
        DELIVERED = 'delivered', 'Delivered'
        CANCELLED = 'cancelled', 'Cancelled'

    class Payment(models.TextChoices):
        MPESA = 'mpesa', 'M-Pesa'
        TIGO = 'tigo', 'Mixx by Yas (Tigo Pesa)'
        AIRTEL = 'airtel', 'Airtel Money'
        HALOPESA = 'halopesa', 'HaloPesa'

    token = models.CharField(max_length=32, unique=True, default=_new_token, editable=False)
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.PROTECT, related_name='orders'
    )
    customer_name = models.CharField(max_length=100)
    customer_phone = models.CharField(max_length=20)
    region = models.CharField(max_length=60)
    delivery_address = models.CharField(max_length=240)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    notes = models.CharField(max_length=240, blank=True)
    payment_method = models.CharField(max_length=10, choices=Payment.choices, default=Payment.MPESA)
    subtotal = models.PositiveIntegerField()
    delivery_fee = models.PositiveIntegerField()
    total = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'#{self.short_code} {self.customer_name} ({self.restaurant.name})'

    @property
    def short_code(self):
        return self.token[:6].upper()

    @property
    def is_active(self):
        return self.status not in (self.Status.DELIVERED, self.Status.CANCELLED)

    @property
    def status_steps(self):
        """(status, label, reached) tuples for the tracking timeline."""
        steps = [
            (self.Status.PENDING, 'Order received'),
            (self.Status.ACCEPTED, 'Restaurant accepted'),
            (self.Status.PREPARING, 'Preparing'),
            (self.Status.ON_THE_WAY, 'On the way'),
            (self.Status.DELIVERED, 'Delivered'),
        ]
        order = [s[0] for s in steps]
        current = self.status
        reached_until = order.index(current) if current in order else -1
        return [
            (status, label, order.index(status) <= reached_until)
            for status, label in steps
        ]


class FoodOrderItem(models.Model):
    order = models.ForeignKey(FoodOrder, on_delete=models.CASCADE, related_name='items')
    item_name = models.CharField(max_length=120)
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.unit_price * self.quantity
