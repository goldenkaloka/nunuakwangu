from django.contrib import admin

from .models import Banner, Store, TrustReport


class BannerInline(admin.TabularInline):
    model = Banner
    extra = 1

@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'owner', 'whatsapp_number', 'is_verified', 'is_active', 'views_count', 'created_at']
    list_filter = ['is_verified', 'is_active', 'created_at']
    search_fields = ['name', 'slug', 'owner__username', 'whatsapp_number']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [BannerInline]
    actions = ['mark_verified', 'mark_unverified']

    @admin.action(description='Thibitisha maduka yaliyochaguliwa (Nunua Salama)')
    def mark_verified(self, request, queryset):
        updated = queryset.update(is_verified=True)
        self.message_user(request, f"Maduka {updated} yamethibitishwa.")

    @admin.action(description='Ondoa uthibitisho kwenye maduka yaliyochaguliwa')
    def mark_unverified(self, request, queryset):
        updated = queryset.update(is_verified=False)
        self.message_user(request, f"Maduka {updated} yameondolewa uthibitisho.")

@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'store', 'product', 'is_active', 'display_order', 'created_at']
    list_filter = ['is_active', 'store']
    search_fields = ['title', 'store__name']

@admin.register(TrustReport)
class TrustReportAdmin(admin.ModelAdmin):
    list_display = ['reference', 'category', 'store_name', 'order_number', 'reporter_name', 'reporter_phone', 'status', 'created_at']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['store_name', 'order_number', 'reporter_name', 'reporter_phone', 'details']
    readonly_fields = ['created_at', 'resolved_at']
    list_editable = ['status']
