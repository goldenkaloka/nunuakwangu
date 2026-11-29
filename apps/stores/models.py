from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from nunua_kwangu.imaging import to_webp


class Store(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='store')
    name = models.CharField(max_length=100, verbose_name="Jina la Duka")
    slug = models.SlugField(max_length=60, unique=True, verbose_name="Store Handle / Bio Slug", help_text="Mfano: nunuakwangu.com/store/juma-fashion")
    logo = models.ImageField(upload_to='stores/logos/', blank=True, null=True, verbose_name="Nembo / Picha ya Duka")
    bio = models.TextField(blank=True, verbose_name="Maelezo Mafupi (Bio)", help_text="Maelezo yanayoonekana juu ya duka lako")
    location = models.CharField(max_length=150, blank=True, verbose_name="Mahali Lilipo Duka", help_text="Mfano: Kariakoo, Dar es Salaam")
    whatsapp_number = models.CharField(max_length=20, verbose_name="Namba ya WhatsApp ya Oda", help_text="Mfano: 255712345678")
    phone_number = models.CharField(max_length=20, blank=True, verbose_name="Namba Nyingine ya Simu")
    
    # Social handles
    instagram_handle = models.CharField(max_length=60, blank=True, verbose_name="Instagram Handle", help_text="Mfano: @juma_fashion")
    tiktok_handle = models.CharField(max_length=60, blank=True, verbose_name="TikTok Handle", help_text="Mfano: @jumafashion")
    
    # Custom styling
    theme_color = models.CharField(max_length=20, default="#0F172A", verbose_name="Rangi ya Duka (Hex)", help_text="Mfano: #0F172A, #2563EB, #DC2626")

    # Buyer-facing storefront experience (chosen by the seller)
    experience = models.CharField(
        max_length=20,
        choices=[('classic', 'Classic'), ('brand', 'Brand')],
        default='classic',
        verbose_name="Muonekano wa Duka",
        help_text="Muonekano ambao wateja wako watauona wanapofungua duka lako.",
    )
    
    # Lipa Namba Details (For manual / direct mobile money payment option)
    lipa_namba_type = models.CharField(max_length=50, blank=True, verbose_name="Aina ya Lipa Namba", help_text="Mfano: M-Pesa Till, Tigo Lipa, Selcom Pay, CRDB Lipa")
    lipa_namba_number = models.CharField(max_length=50, blank=True, verbose_name="Namba ya Malipo")
    lipa_namba_name = models.CharField(max_length=100, blank=True, verbose_name="Jina Lililosajiliwa Lipa Namba")

    is_verified = models.BooleanField(default=False, verbose_name="Duka Limethibitishwa (Verified Badge)")
    is_active = models.BooleanField(default=True, verbose_name="Duka Liko Hewani")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Waliotembelea")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # --- Subscription / Trial Fields ---
    trial_ends_at = models.DateTimeField(null=True, blank=True, verbose_name="Trial Inaisha")
    subscription_expires_at = models.DateTimeField(null=True, blank=True, verbose_name="Subscription Inaisha")
    is_subscription_active = models.BooleanField(default=False, verbose_name="Subscription Iko Active")

    @property
    def is_in_trial(self):
        """Wiki 2 za kwanza za bure."""
        if self.trial_ends_at:
            return timezone.now() < self.trial_ends_at
        return False

    @property
    def is_subscription_valid(self):
        """Subscription ya kulipwa iko valid."""
        if self.subscription_expires_at:
            return timezone.now() < self.subscription_expires_at
        return False

    @property
    def can_receive_orders(self):
        """Je, duka linaweza kupokea oda? (Trial au subscription inaendelea)"""
        return self.is_in_trial or self.is_subscription_valid

    @property
    def trial_days_remaining(self):
        """Siku zilizobaki za trial."""
        if self.is_in_trial:
            delta = self.trial_ends_at - timezone.now()
            return max(0, delta.days)
        return 0

    def activate_trial(self):
        """Anzisha trial ya wiki 2 mara store inapotengenezwa."""
        if not self.trial_ends_at:
            self.trial_ends_at = timezone.now() + timedelta(days=14)
            self.save(update_fields=['trial_ends_at'])

    def extend_subscription(self, days=30):
        """Ongeza subscription baada ya malipo (default: mwezi 1)."""
        base = max(timezone.now(), self.subscription_expires_at or timezone.now())
        self.subscription_expires_at = base + timedelta(days=days)
        self.is_subscription_active = True
        self.save(update_fields=['subscription_expires_at', 'is_subscription_active'])

    def save(self, *args, **kwargs):
        # Nembo mpya: WebP iliyobanwa (kiwango cha juu 512px kinatosha)
        if self.logo and not getattr(self.logo, '_committed', True):
            optimized = to_webp(self.logo, max_side=512)
            if optimized:
                self.logo = optimized

        if not self.slug:
            self.slug = slugify(self.name)
        # Format whatsapp number to digits only if provided
        if self.whatsapp_number:
            cleaned = "".join(filter(str.isdigit, self.whatsapp_number))
            if cleaned.startswith('0'):
                cleaned = '255' + cleaned[1:]
            self.whatsapp_number = cleaned
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('storefront:store_home', args=[self.slug])

    def __str__(self):
        return f"{self.name} (@{self.slug})"

class StoreSubscriptionPayment(models.Model):
    """Rekodi ya kila malipo ya subscription ya TZS 1,000."""
    STATUS_CHOICES = [
        ('pending', 'Inasubiri Uthibitisho'),
        ('confirmed', 'Imethibitishwa'),
        ('rejected', 'Imekataliwa'),
    ]

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='subscription_payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=1000.00, verbose_name="Kiasi (TZS)")
    reference = models.CharField(max_length=100, blank=True, verbose_name="Namba ya Kumbukumbu ya Malipo")
    payer_phone = models.CharField(max_length=20, blank=True, verbose_name="Namba ya Simu Iliyolipa")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    days_granted = models.PositiveIntegerField(default=30, verbose_name="Siku Zilizotolewa")
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='confirmed_subscriptions',
        verbose_name="Aliyethibitisha (Admin)"
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, verbose_name="Maelezo ya Ziada")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Malipo ya Subscription"
        verbose_name_plural = "Malipo ya Subscription"

    def __str__(self):
        return f"{self.store.name} — TZS {self.amount} ({self.get_status_display()}) — {self.created_at.strftime('%d %b %Y')}"

    def confirm(self, admin_user=None):
        """Admin anathibitisha malipo → store inapata mwezi mmoja zaidi."""
        self.status = 'confirmed'
        self.confirmed_by = admin_user
        self.confirmed_at = timezone.now()
        self.save(update_fields=['status', 'confirmed_by', 'confirmed_at'])
        self.store.extend_subscription(days=self.days_granted)

class Banner(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='banners')
    title = models.CharField(max_length=100, verbose_name="Kichwa cha Bango / Ofa", help_text="Mfano: 'OFISI YA IJUMAA KUU - 30% OFF'")
    subtitle = models.CharField(max_length=200, blank=True, verbose_name="Maelezo Madogo", help_text="Mfano: 'Tumia ofa hii leo kabla haijaisha!'")
    image = models.ImageField(upload_to='stores/banners/', verbose_name="Picha ya Bango")
    product = models.ForeignKey('products.Product', on_delete=models.SET_NULL, null=True, blank=True, related_name='linked_banners', verbose_name="Unganisha na Bidhaa Maalum")
    cta_text = models.CharField(max_length=50, default="Nunua Sasa", verbose_name="Maneno ya Kitufe")
    is_active = models.BooleanField(default=True, verbose_name="Bango Liko Hewani")
    display_order = models.PositiveIntegerField(default=0, verbose_name="Mpangilio (Order)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', '-created_at']

    def save(self, *args, **kwargs):
        # Picha ya bango: WebP iliyobanwa (kiwango cha juu 1600px)
        if self.image and not getattr(self.image, '_committed', True):
            optimized = to_webp(self.image)
            if optimized:
                self.image = optimized
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} - {self.store.name}"


class TrustReport(models.Model):
    """Malalamiko ya mnunuzi yanayopitiwa na timu ya Nunua Kwangu."""

    CATEGORY_CHOICES = [
        ('not_received', 'Mzigo haujafika'),
        ('wrong_item', 'Bidhaa isiyo sahihi au iliyoharibika'),
        ('seller_unresponsive', 'Muuzaji hajibu'),
        ('fake_store', 'Duka la uongo au taarifa za kupotosha'),
        ('payment_issue', 'Tatizo la malipo'),
        ('other', 'Tatizo lingine'),
    ]
    STATUS_CHOICES = [
        ('new', 'Mpya'),
        ('reviewing', 'Inachunguzwa'),
        ('resolved', 'Imeshughulikiwa'),
    ]

    store = models.ForeignKey(
        Store, on_delete=models.SET_NULL, null=True, blank=True, related_name='trust_reports',
        verbose_name="Duka",
    )
    store_name = models.CharField(max_length=100, blank=True, verbose_name="Jina la Duka (snapshot)")
    order_number = models.CharField(max_length=30, blank=True, verbose_name="Namba ya Oda")
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, verbose_name="Aina ya Tatizo")
    reporter_name = models.CharField(max_length=100, verbose_name="Jina Lako")
    reporter_phone = models.CharField(max_length=20, verbose_name="Namba ya Simu")
    details = models.TextField(verbose_name="Maelezo ya Tatizo")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name="Hadhi")
    admin_note = models.TextField(blank=True, verbose_name="Maelezo ya Timu")
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Ripoti ya Tatizo"
        verbose_name_plural = "Ripoti za Matatizo"

    def save(self, *args, **kwargs):
        if self.store and not self.store_name:
            self.store_name = self.store.name
        super().save(*args, **kwargs)

    @property
    def reference(self):
        return f"RPT-{self.pk:05d}" if self.pk else "RPT"

    def __str__(self):
        return f"{self.reference} - {self.get_category_display()} ({self.store_name or 'Bila duka'})"
