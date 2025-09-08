from django.urls import path
from .views import (
    UserRegisterView, UserDeleteView, UserSearchView,
    UserListView, UserCreateView, UserUpdateView,
    user_delete_view, user_restore_view
)

urlpatterns = [
    # API endpoints
    path('register/', UserRegisterView.as_view(), name='user-register'),
    path('delete/<int:pk>/', UserDeleteView.as_view(), name='user-delete'),
    path('search/', UserSearchView.as_view(), name='user-search'),
    
    # Web panel URLs
    path('', UserListView.as_view(), name='user_list'),
    path('add/', UserCreateView.as_view(), name='user_add'),
    path('edit/<int:pk>/', UserUpdateView.as_view(), name='user_edit'),
    path('delete-web/<int:pk>/', user_delete_view, name='user_delete'),
    path('restore/<int:pk>/', user_restore_view, name='user_restore'),
]
