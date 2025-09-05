from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import Machine
from .forms import MachineForm, MachineSearchForm


def machine_list(request):
    """售货机列表视图"""
    search_form = MachineSearchForm(request.GET)
    machines = Machine.objects.filter(is_deleted=False)
    
    # 搜索功能
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        status_filter = search_form.cleaned_data.get('status')
        
        if search_query:
            machines = machines.filter(
                Q(machine_id__icontains=search_query) | 
                Q(address__icontains=search_query)
            )
        
        if status_filter:
            machines = machines.filter(status=status_filter)
    
    # 分页
    paginator = Paginator(machines, 10)  # 每页显示10条
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'active_menu': 'machines',
        'page_obj': page_obj,
        'search_form': search_form,
        'total_count': machines.count(),
    }
    return render(request, 'machines/machine_list.html', context)


def machine_create(request):
    """创建售货机"""
    if request.method == 'POST':
        form = MachineForm(request.POST)
        if form.is_valid():
            machine = form.save()
            messages.success(request, f'售货机 {machine.machine_id} 注册成功！')
            return redirect('machine_list')
    else:
        form = MachineForm()
    
    context = {
        'active_menu': 'machines',
        'form': form,
        'title': '注册售货机',
        'action': '注册',
    }
    return render(request, 'machines/machine_form.html', context)


def machine_edit(request, pk):
    """编辑售货机"""
    machine = get_object_or_404(Machine, pk=pk, is_deleted=False)
    
    if request.method == 'POST':
        form = MachineForm(request.POST, instance=machine)
        if form.is_valid():
            form.save()
            messages.success(request, f'售货机 {machine.machine_id} 更新成功！')
            return redirect('machine_list')
    else:
        form = MachineForm(instance=machine)
    
    context = {
        'active_menu': 'machines',
        'form': form,
        'machine': machine,
        'title': '编辑售货机',
        'action': '更新',
    }
    return render(request, 'machines/machine_form.html', context)


def machine_detail(request, pk):
    """售货机详情"""
    machine = get_object_or_404(Machine, pk=pk, is_deleted=False)
    
    context = {
        'active_menu': 'machines',
        'machine': machine,
    }
    return render(request, 'machines/machine_detail.html', context)


@require_POST
def machine_delete(request, pk):
    """删除售货机（软删除）"""
    machine = get_object_or_404(Machine, pk=pk, is_deleted=False)
    machine.delete()  # 调用模型的软删除方法
    messages.success(request, f'售货机 {machine.machine_id} 已删除！')
    return redirect('machine_list')


def machine_confirm_delete(request, pk):
    """确认删除页面"""
    machine = get_object_or_404(Machine, pk=pk, is_deleted=False)
    
    context = {
        'active_menu': 'machines',
        'machine': machine,
    }
    return render(request, 'machines/machine_confirm_delete.html', context)


# API接口
@csrf_exempt
def machine_count_api(request):
    """获取售货机数量API"""
    if request.method == 'GET':
        total_count = Machine.objects.filter(is_deleted=False).count()
        online_count = Machine.objects.filter(is_deleted=False, status='active').count()
        
        return JsonResponse({
            'total_count': total_count,
            'online_count': online_count,
            'offline_count': total_count - online_count,
        })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)
