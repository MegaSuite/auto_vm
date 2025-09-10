from django.shortcuts import render
from users.models import User
from machines.models import Machine, Purchase
from products.models import Product
from django.db.models import Sum, Count, F
from decimal import Decimal

def dashboard_view(request):
    """
    Dashboard homepage view
    """
    
    context = {
        'active_menu': 'dashboard',
    }
    return render(request, 'dashboard/index.html', context)

def statistics_view(request):
    """
    Data statistics view showing top selling machines and products
    """
    # 获取销售额最多的五台售货机
    top_machines = Machine.objects.annotate(
        total_sales=Sum('purchases__total_amount', default=Decimal('0.00'))
    ).order_by('-total_sales')[:5]
    
    # 获取销售额最多的五种商品
    top_products = Product.objects.annotate(
        total_sales=Sum('purchases__total_amount', default=Decimal('0.00'))
    ).order_by('-total_sales')[:5]
    
    context = {
        'active_menu': 'statistics',
        'top_machines': top_machines,
        'top_products': top_products,
    }
    return render(request, 'dashboard/statistics.html', context)
