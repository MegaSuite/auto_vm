from django.urls import path
from . import views

urlpatterns = [
    # Web页面 - 售货机
    path('', views.machine_list, name='machine_list'),
    path('create/', views.machine_create, name='machine_create'),
    path('<int:pk>/', views.machine_detail, name='machine_detail'),
    path('<int:pk>/edit/', views.machine_edit, name='machine_edit'),
    path('<int:pk>/delete/', views.machine_confirm_delete, name='machine_confirm_delete'),
    path('<int:pk>/delete/confirm/', views.machine_delete, name='machine_delete'),
    
    # Web页面 - 库存管理
    path('<int:machine_pk>/inventory/', views.inventory_list, name='inventory_list'),
    path('<int:machine_pk>/inventory/add/', views.inventory_add, name='inventory_add'),
    path('<int:machine_pk>/inventory/<int:inventory_pk>/edit/', views.inventory_edit, name='inventory_edit'),
    path('<int:machine_pk>/inventory/<int:inventory_pk>/delete/', views.inventory_delete, name='inventory_delete'),
    
    # Web页面 - 购买记录
    path('purchases/', views.purchase_list, name='purchase_list'),
    path('purchases/<int:pk>/', views.purchase_detail, name='purchase_detail'),
    
    # API接口
    path('api/count/', views.machine_count_api, name='machine_count_api'),
    
    # MQTT API接口
    path('api/mqtt/inventory/update/', views.mqtt_inventory_update_api, name='mqtt_inventory_update_api'),
    path('api/mqtt/inventory/request/<str:machine_id>/', views.mqtt_inventory_request_api, name='mqtt_inventory_request_api'),
    path('api/mqtt/purchase/', views.mqtt_purchase_api, name='mqtt_purchase_api'),
]
