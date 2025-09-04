from django.shortcuts import render
from users.models import User

def dashboard_view(request):
    """
    Dashboard homepage view
    """
    
    context = {
        'active_menu': 'dashboard',
    }
    return render(request, 'dashboard/index.html', context)
