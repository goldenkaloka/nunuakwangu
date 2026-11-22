from django.contrib import admin

from .models import Order, OrderItem, Payout, Wallet


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'unit_price', 'quantity', 'subtotal']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'store', 'customer_name', 'customer_phone', 'total_amount', 'platform_fee', 'seller_amount', 'is_settled', 'status', 'payment_method', 'payment_status', 'created_at']
    list_filter = ['status', 'payment_status', 'is_settled', 'payment_method', 'store', 'created_at']
    search_fields = ['order_number', 'customer_name', 'customer_phone', 'store__name']
    inlines = [OrderItemInline]

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['store', 'pending_balance', 'total_withdrawn', 'total_platform_fees', 'updated_at']
    search_fields = ['store__name', 'store__slug']

@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ['payout_reference', 'store', 'gross_amount', 'platform_fee', 'net_amount', 'channel', 'account_number', 'status', 'created_at']
    list_filter = ['status', 'channel', 'created_at']
    search_fields = ['payout_reference', 'store__name', 'account_number', 'recipient_name']

