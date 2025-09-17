from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import json
from .models import Machine, Inventory, Purchase
from products.models import Product
from .forms import MachineForm, MachineSearchForm, InventoryForm, InventoryUpdateForm
from . import mqtt


# 购买记录管理
def purchase_list(request):
    """购买记录列表"""
    purchases = Purchase.objects.all()
    
    # 分页
    paginator = Paginator(purchases, 10)  # 每页显示10条
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'active_menu': 'purchases',
        'page_obj': page_obj,
        'total_count': purchases.count(),
        'title': '销售记录'
    }
    return render(request, 'machines/purchase_list.html', context)


def purchase_detail(request, pk):
    """购买记录详情"""
    purchase = get_object_or_404(Purchase, pk=pk)
    
    context = {
        'active_menu': 'purchases',
        'purchase': purchase,
        'title': '销售详情'
    }
    return render(request, 'machines/purchase_detail.html', context)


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
        # 记录旧状态
        old_status = machine.status
        
        form = MachineForm(request.POST, instance=machine)
        if form.is_valid():
            updated_machine = form.save()
            
            # 检查状态是否改变，如果改变则通过MQTT发送状态命令
            if updated_machine.status != old_status:
                try:
                    success = mqtt.publish_machine_status(updated_machine.machine_id, updated_machine.status)
                    if success:
                        messages.success(request, f'售货机 {machine.machine_id} 更新成功！状态命令已发送。')
                    else:
                        messages.warning(request, f'售货机 {machine.machine_id} 更新成功，但状态命令发送失败，请检查MQTT连接。')
                except Exception as e:
                    messages.error(request, f'售货机 {machine.machine_id} 更新成功，但状态命令发送出错: {str(e)}')
            else:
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


# 库存管理
def inventory_list(request, machine_pk):
    """库存管理列表"""
    machine = get_object_or_404(Machine, pk=machine_pk, is_deleted=False)
    inventories = Inventory.objects.filter(machine=machine)
    
    # 分页
    paginator = Paginator(inventories, 10)  # 每页显示10条
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'active_menu': 'machines',
        'machine': machine,
        'page_obj': page_obj,
        'total_count': inventories.count(),
    }
    return render(request, 'machines/inventory_list.html', context)


def inventory_add(request, machine_pk):
    """添加库存"""
    machine = get_object_or_404(Machine, pk=machine_pk, is_deleted=False)
    
    if request.method == 'POST':
        form = InventoryForm(request.POST, machine=machine)
        if form.is_valid():
            inventory = form.save(commit=False)
            inventory.machine = machine
            inventory.save()
            messages.success(request, f'商品 {inventory.product.name} 已添加到售货机 {machine.machine_id}！')
            return redirect('inventory_list', machine_pk=machine.pk)
    else:
        form = InventoryForm(machine=machine)
    
    context = {
        'active_menu': 'machines',
        'form': form,
        'machine': machine,
        'title': '添加商品',
        'action': '添加',
    }
    return render(request, 'machines/inventory_form.html', context)


def inventory_edit(request, machine_pk, inventory_pk):
    """编辑库存"""
    machine = get_object_or_404(Machine, pk=machine_pk, is_deleted=False)
    inventory = get_object_or_404(Inventory, pk=inventory_pk, machine=machine)
    
    if request.method == 'POST':
        form = InventoryUpdateForm(request.POST, instance=inventory)
        if form.is_valid():
            form.save()
            messages.success(request, f'商品 {inventory.product.name} 的库存已更新！')
            return redirect('inventory_list', machine_pk=machine.pk)
    else:
        form = InventoryUpdateForm(instance=inventory)
    
    context = {
        'active_menu': 'machines',
        'form': form,
        'machine': machine,
        'inventory': inventory,
        'title': '编辑库存',
        'action': '更新',
    }
    return render(request, 'machines/inventory_edit_form.html', context)


@require_POST
def inventory_delete(request, machine_pk, inventory_pk):
    """删除库存"""
    machine = get_object_or_404(Machine, pk=machine_pk, is_deleted=False)
    inventory = get_object_or_404(Inventory, pk=inventory_pk, machine=machine)
    product_name = inventory.product.name
    
    inventory.delete()
    messages.success(request, f'商品 {product_name} 已从售货机 {machine.machine_id} 移除！')
    return redirect('inventory_list', machine_pk=machine.pk)


# 通知API接口
@api_view(['GET'])
def get_notifications(request):
    """获取所有通知"""
    from .models import Notification
    
    # 获取最近100条通知
    notifications = Notification.objects.all().order_by('-created_at')[:100]
    
    # 构建响应数据
    data = []
    for notification in notifications:
        data.append({
            'id': notification.id,
            'machine_id': notification.machine_id,
            'type': notification.notification_type,
            'message': notification.message,
            'created_at': notification.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_read': notification.is_read
        })
    
    return Response(data)


@api_view(['GET'])
def get_unread_notifications_count(request):
    """获取未读通知数量"""
    from .models import Notification
    
    count = Notification.objects.filter(is_read=False).count()
    return Response({'unread_count': count})


@api_view(['POST'])
def mark_notifications_as_read(request):
    """将所有通知标记为已读"""
    from .models import Notification
    
    Notification.objects.filter(is_read=False).update(is_read=True)
    return Response({'status': 'success', 'message': '所有通知已标记为已读'})


@api_view(['POST'])
def mark_notification_as_read(request, notification_id):
    """将单个通知标记为已读"""
    from .models import Notification
    
    try:
        notification = Notification.objects.get(id=notification_id)
        notification.is_read = True
        notification.save()
        return Response({'status': 'success', 'message': '通知已标记为已读'})
    except Notification.DoesNotExist:
        return Response(
            {'status': 'error', 'message': '通知不存在'}, 
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
def get_machine_statuses(request):
    """获取所有售货机的最新状态"""
    machines = Machine.objects.filter(is_deleted=False)
    
    # 构建响应数据
    data = []
    for machine in machines:
        # 获取状态显示文本
        status_display = ''
        if machine.status == 'active':
            status_display = '在线'
        elif machine.status == 'inactive':
            status_display = '离线'
        elif machine.status == 'maintenance':
            status_display = '维护中'
        elif machine.status == 'error':
            status_display = '故障'
            
        data.append({
            'id': machine.id,
            'machine_id': machine.machine_id,
            'status': machine.status,
            'status_display': status_display,
            'is_online': machine.is_online,
            'last_heartbeat': machine.last_heartbeat.strftime('%Y-%m-%d %H:%M:%S') if machine.last_heartbeat else None
        })
    
    return Response(data)
