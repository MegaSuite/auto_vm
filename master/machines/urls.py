from django.urls import path
from . import views

urlpatterns = [
    # Web页面
    path('', views.machine_list, name='machine_list'),
    path('create/', views.machine_create, name='machine_create'),
    path('<int:pk>/', views.machine_detail, name='machine_detail'),
    path('<int:pk>/edit/', views.machine_edit, name='machine_edit'),
    path('<int:pk>/delete/', views.machine_confirm_delete, name='machine_confirm_delete'),
    path('<int:pk>/delete/confirm/', views.machine_delete, name='machine_delete'),
    
    # API接口
    path('api/count/', views.machine_count_api, name='machine_count_api'),
]
