from django.contrib import admin
from .models import Machine, Inventory, Purchase


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ['machine_id', 'address', 'status', 'is_online', 'created_at', 'is_deleted']
    list_filter = ['status', 'is_deleted', 'created_at']
    search_fields = ['machine_id', 'address']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 20
    
    fieldsets = (
        (None, {
            'fields': ('machine_id', 'address', 'status', 'description')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'last_heartbeat'),
            'classes': ('collapse',)
        }),
        ('状态', {
            'fields': ('is_deleted',),
        }),
    )
    
    def is_online(self, obj):
        return obj.is_online
    is_online.boolean = True
    is_online.short_description = '在线状态'


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ['machine', 'product', 'quantity', 'updated_at']
    list_filter = ['machine', 'product']
    search_fields = ['machine__machine_id', 'product__name']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 20


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'product', 'machine', 'quantity', 'price', 'total_amount', 'timestamp']
    list_filter = ['machine', 'product', 'timestamp']
    search_fields = ['user__username', 'product__name', 'machine__machine_id']
    readonly_fields = ['timestamp']
    list_per_page = 20
    
    fieldsets = (
        (None, {
            'fields': ('user', 'product', 'machine', 'quantity', 'price', 'total_amount')
        }),
        ('时间信息', {
            'fields': ('timestamp',),
            'classes': ('collapse',)
        }),
    )
