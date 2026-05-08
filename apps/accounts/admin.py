from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'phone', 'is_active']
    list_filter = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    fieldsets = UserAdmin.fieldsets + (
        ('CA Tracker', {'fields': ('role', 'phone', 'joined_date')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('CA Tracker', {'fields': ('role', 'phone', 'joined_date')}),
    )
