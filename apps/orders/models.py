import secrets
import uuid
from decimal import Decimal

from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from apps.products.models import Product
from apps.stores.models import Store

PLATFORM_FEE_RATE = Decimal('0.015')  # Tozo ya Nunua Kwangu ni asilimia 1.5%
MAX_OTP_ATTEMPTS = 5  # Kikomo cha majaribio ya OTP kabla ya kuhitaji msaada wa admin

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Inasubiri (Pending)'),
        ('confirmed', 'Imethibitishwa (Confirmed)'),
        ('shipped', 'Iko Njiani (Shipped)'),
        ('delivered', 'Imekamilika (Delivered)'),
        ('cancelled', 'Imeghairiwa (Cancelled)'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('mobile_money', 'Mobile Money (AzamPay / Selcom Push)'),
        ('cash_on_delivery', 'Lipia Ukipokea (Cash on Delivery)'),
        ('whatsapp', 'Agizo la WhatsApp (Direct Order)'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Haijalipwa'),
        ('pending_verification', 'Inasubiri Uhakiki'),
        ('paid', 'Imelipwa'),
        ('refunded', 'Imerudishwa'),
    ]

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=30, unique=True, editable=False, verbose_name="Namba ya Oda")
    
    # Customer Details
    customer_name = models.CharField(max_length=100, verbose_name="Jina la Mteja")
    customer_phone = models.CharField(max_length=20, verbose_name="Namba ya Simu ya Mteja")
    delivery_region = models.CharField(max_length=60, default="Dar es Salaam", verbose_name="Mkoa / Eneo")
    delivery_address = models.TextField(verbose_name="Anwani Kamili ya Kuletewa")
    
    # Financials & Status
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Jumla ya Gharama (TZS)")
    platform_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Tozo ya Mfumo 1.5% (TZS)")
    seller_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Kiasi Halisi cha Muuzaji (TZS)")
    is_settled = models.BooleanField(default=False, verbose_name="Kimeshalipwa kwa Muuzaji")

    # Nunua Salama: malipo yaliyokusanywa na Nunua Kwangu hushikiliwa hadi
    # mteja ampe muuzaji OTP kuthibitisha amepokea mzigo.
    is_protected = models.BooleanField(default=False, db_index=True, verbose_name="Malipo Yalindwa (Nunua Salama)")
    delivery_otp = models.CharField(max_length=12, blank=True, verbose_name="OTP ya Uthibitisho wa Mzigo")
    delivery_otp_sent_at = models.DateTimeField(null=True, blank=True, verbose_name="Muda OTP Ilipotumwa")
    delivery_otp_attempts = models.PositiveSmallIntegerField(default=0, verbose_name="Majaribio ya OTP")
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name="Muda wa Kuwasilisha")
    buyer_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name="Mteja Alithibitisha Kupokea")
    auto_confirmed = models.BooleanField(default=False, verbose_name="Ilithibitishwa Kiotomatiki")
    refunded_at = models.DateTimeField(null=True, blank=True, verbose_name="Muda wa Kurejesha Fedha")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Hadhi ya Oda")
    payment_method = models.CharField(max_length=30, choices=PAYMENT_METHOD_CHOICES, default='mobile_money', verbose_name="Njia ya Malipo")
    payment_status = models.CharField(max_length=30, choices=PAYMENT_STATUS_CHOICES, default='unpaid', verbose_name="Hadhi ya Malipo")
    payment_reference = models.CharField(max_length=100, blank=True, verbose_name="Reference / Muamala ID")
    
    notes = models.TextField(blank=True, verbose_name="Maelezo ya Ziada ya Mteja")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def calculate_splits(self):
        """Hesabu tozo ya 1.5% na kiasi cha muuzaji 98.5%"""
        if self.total_amount:
            self.platform_fee = (self.total_amount * PLATFORM_FEE_RATE).quantize(Decimal('0.01'))
            self.seller_amount = (self.total_amount - self.platform_fee).quantize(Decimal('0.01'))
        return self.seller_amount, self.platform_fee

    def save(self, *args, **kwargs):
        if not self.order_number:
            short_id = uuid.uuid4().hex[:6].upper()
            self.order_number = f"NK-{short_id}"
        if not self.platform_fee and not self.seller_amount and self.total_amount:
            self.calculate_splits()
        if self.status == 'delivered' and not self.delivered_at:
            self.delivered_at = timezone.now()
        super().save(*args, **kwargs)

    def generate_delivery_otp(self):
        """Huunda OTP ya tarakimu 6 kwa ajili ya mteja kuthibitisha kupokea mzigo."""
        self.delivery_otp = f"{secrets.randbelow(1000000):06d}"
        self.delivery_otp_sent_at = timezone.now()
        self.delivery_otp_attempts = 0
        return self.delivery_otp

    @property
    def protection_is_holding(self):
        """Malipo yamezuiwa hadi OTP iingizwe na muuzaji (au admin override)."""
        if not self.is_protected or self.payment_status != 'paid' or self.is_settled:
            return False
        return self.buyer_confirmed_at is None

    def __str__(self):
        return f"{self.order_number} - {self.customer_name} (TZS {self.total_amount:,.0f})"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=150)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = self.unit_price * self.quantity
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity}x {self.product_name} ({self.order.order_number})"


class Wallet(models.Model):
    store = models.OneToOneField(Store, on_delete=models.CASCADE, related_name='wallet')
    pending_balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Salio Linalosubiri Malipo (TZS)")
    total_withdrawn = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Jumla Iliyolipwa (TZS)")
    total_platform_fees = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Jumla ya Tozo ya 1.5% (TZS)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def credit_order(self, order):
        """
        Huhesabu tozo ya asilimia 1.5% ya Nunua Kwangu na kuingiza salio halisi (98.5%)
        kwenye waleti ya muuzaji inayosubiri malipo ya jioni.
        """
        if not order.seller_amount or order.seller_amount == 0:
            order.calculate_splits()
            order.save(update_fields=['platform_fee', 'seller_amount'])

        self.pending_balance += order.seller_amount
        self.total_platform_fees += order.platform_fee
        self.save(update_fields=['pending_balance', 'total_platform_fees', 'updated_at'])
        return order.seller_amount, order.platform_fee

    def __str__(self):
        return f"Wallet ya {self.store.name} - Inasubiri: TZS {self.pending_balance:,.0f}"


class Payout(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Inasubiri (Pending)'),
        ('processing', 'Inatumwa (Processing)'),
        ('completed', 'Imekamilika (Completed)'),
        ('failed', 'Imeshindikana (Failed)'),
    ]

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='payouts')
    payout_reference = models.CharField(max_length=40, unique=True, editable=False, verbose_name="Namba ya Malipo")
    gross_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Jumla ya Mauzo (TZS)")
    platform_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Tozo ya Mfumo 1.5% (TZS)")
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Kiasi Halisi Kilicholipwa (TZS)")
    
    channel = models.CharField(max_length=60, default="M-Pesa Till", verbose_name="Njia ya Malipo")
    account_number = models.CharField(max_length=50, verbose_name="Lipa Namba / Simu")
    recipient_name = models.CharField(max_length=100, blank=True, verbose_name="Jina Lililopokea")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed', verbose_name="Hadhi ya Malipo")
    
    orders = models.ManyToManyField(Order, related_name='payout_records', blank=True)
    notes = models.TextField(blank=True, verbose_name="Maelezo ya Ziada")
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.payout_reference:
            today_str = timezone.now().strftime('%Y%m%d')
            short_id = uuid.uuid4().hex[:6].upper()
            self.payout_reference = f"PO-{today_str}-{short_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.payout_reference} - {self.store.name} (TZS {self.net_amount:,.0f})"


@receiver(post_save, sender=Store)
def auto_create_store_wallet(sender, instance, created, **kwargs):
    if created:
        Wallet.objects.get_or_create(store=instance)

