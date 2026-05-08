from django.contrib import admin

from .models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'client_type', 'pan', 'gstin', 'contact_person', 'is_active']
    list_editable = ['is_active']
    list_filter = ['client_type', 'is_active']
    search_fields = ['name', 'pan', 'gstin']
    date_hierarchy = 'created_at'
