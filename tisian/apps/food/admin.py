from django.contrib import admin

from .models import FoodOrder, FoodOrderItem, MenuCategory, MenuItem, Restaurant


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 0


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('name', 'region', 'is_open', 'delivery_fee', 'prep_time', 'owner')
    list_filter = ('is_open', 'region')
    search_fields = ('name', 'address', 'phone')
    readonly_fields = ('slug', 'created_at')


@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'restaurant', 'sort_order')
    list_filter = ('restaurant',)
    inlines = [MenuItemInline]


class FoodOrderItemInline(admin.TabularInline):
    model = FoodOrderItem
    extra = 0
    readonly_fields = ('item_name', 'unit_price', 'quantity')


@admin.register(FoodOrder)
class FoodOrderAdmin(admin.ModelAdmin):
    list_display = ('short_code', 'customer_name', 'restaurant', 'total', 'status', 'created_at')
    list_filter = ('status', 'payment_method', 'restaurant')
    search_fields = ('token', 'customer_name', 'customer_phone')
    readonly_fields = ('token', 'created_at', 'updated_at')
    inlines = [FoodOrderItemInline]
