from django.contrib import admin
from .models import Machine, Inventory, Purchase, Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['machine_id', 'notification_type', 'message', 'created_at', 'is_read']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['machine_id', 'message']
    readonly_fields = ['created_at']
    list_per_page = 20
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = "将选中的通知标记为已读"
    
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
    mark_as_unread.short_description = "将选中的通知标记为未读"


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
