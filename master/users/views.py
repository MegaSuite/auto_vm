from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import Http404
from django.db.models import Q
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import User
from .serializers import UserSerializer
from .forms import UserForm, UserSearchForm

# Create your views here.

class UserRegisterView(APIView):
    """
    API endpoint for user registration
    """
    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserDeleteView(APIView):
    """
    API endpoint for soft deleting a user by ID
    """
    def get_object(self, pk):
        try:
            return User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise Http404
    
    def put(self, request, pk):
        user = self.get_object(pk)
        user.is_deleted = True
        user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

# Web Panel Views
class UserListView(ListView):
    model = User
    template_name = 'users/user_list.html'
    context_object_name = 'page_obj'
    paginate_by = 10
    
    def get_queryset(self):
        queryset = User.objects.all().order_by('-created_time')
        search = self.request.GET.get('search', None)
        status_filter = self.request.GET.get('status', None)
        
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) | 
                Q(phone__icontains=search)
            )
        
        if status_filter == 'active':
            queryset = queryset.filter(is_deleted=False)
        elif status_filter == 'deleted':
            queryset = queryset.filter(is_deleted=True)
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = UserSearchForm(self.request.GET)
        context['total_count'] = self.get_queryset().count()
        context['active_menu'] = 'users'
        return context

class UserCreateView(CreateView):
    model = User
    form_class = UserForm
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('user_list')
    
    def form_valid(self, form):
        messages.success(self.request, '用户创建成功！')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_menu'] = 'users'
        return context

class UserUpdateView(UpdateView):
    model = User
    form_class = UserForm
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('user_list')
    
    def form_valid(self, form):
        messages.success(self.request, '用户更新成功！')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_menu'] = 'users'
        return context

def user_delete_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        user.is_deleted = True
        user.save()
        messages.success(request, f'用户 {user.username} 已删除')
        return redirect('user_list')
    
    return render(request, 'users/user_confirm_delete.html', {
        'user': user,
        'active_menu': 'users'
    })

def user_restore_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    user.is_deleted = False
    user.save()
    messages.success(request, f'用户 {user.username} 已恢复')
    return redirect('user_list')


class UserSearchView(APIView):
    """
    API endpoint for searching users by phone number
    """
    def get(self, request):
        phone = request.query_params.get('phone', None)
        
        if not phone:
            return Response(
                {"error": "Phone parameter is required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            user = User.objects.get(phone=phone, is_deleted=False)
            serializer = UserSerializer(user)
            return Response(serializer.data)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
