"""
URL configuration for vendingmanager project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from .views import dashboard_view, statistics_view
from rest_framework.decorators import api_view
from rest_framework.response import Response
from users.models import User

# API endpoint for user count
@api_view(['GET'])
def user_count_api(request):
    count = User.objects.filter(is_deleted=False).count()
    return Response({'count': count})

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Dashboard
    path('', dashboard_view, name='dashboard'),
    path('statistics/', statistics_view, name='statistics'),
    
    # API endpoints
    path('api/user/', include('users.urls')),
    path('api/user/count/', user_count_api, name='api-user-count'),
    
    # Web panel URLs
    path('users/', include('users.urls')),
    path('products/', include('products.urls')),
    path('machines/', include('machines.urls')),
]
