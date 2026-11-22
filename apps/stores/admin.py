from django.contrib import admin

from .models import Banner, Store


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

@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'store', 'product', 'is_active', 'display_order', 'created_at']
    list_filter = ['is_active', 'store']
    search_fields = ['title', 'store__name']
