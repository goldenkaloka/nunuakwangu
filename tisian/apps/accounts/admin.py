from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ('username', 'phone', 'first_name', 'last_name', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = DjangoUserAdmin.fieldsets + (('Tisian', {'fields': ('phone', 'role')}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ('Tisian', {'fields': ('phone', 'role')}),
    )
