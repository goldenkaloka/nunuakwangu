from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Taarifa za Nunua Kwangu', {'fields': ('phone_number', 'is_seller')}),
    )
    list_display = ['username', 'email', 'phone_number', 'is_seller', 'is_staff', 'date_joined']
    list_filter = ['is_seller', 'is_staff', 'is_active']
