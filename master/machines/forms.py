from django import forms
from .models import Machine, Inventory
from products.models import Product


class MachineForm(forms.ModelForm):
    """售货机表单"""
    
    class Meta:
        model = Machine
        fields = ['machine_id', 'address', 'status', 'description']
        widgets = {
            'machine_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入售货机ID'
            }),
            'address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入安装地址'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': '请输入描述信息（可选）'
            }),
        }
        
    def clean_machine_id(self):
        machine_id = self.cleaned_data.get('machine_id')
        if machine_id:
            # 检查是否已存在（排除软删除的记录）
            if Machine.objects.filter(machine_id=machine_id, is_deleted=False).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('该售货机ID已存在，请使用其他ID。')
        return machine_id


class MachineSearchForm(forms.Form):
    """售货机搜索表单"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '搜索售货机ID或地址...'
        })
    )
    status = forms.ChoiceField(
        required=False,
        choices=[('', '全部状态')] + [
            ('active', '在线'),
            ('inactive', '离线'),
            ('maintenance', '维护中'),
            ('error', '故障'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )


class InventoryForm(forms.ModelForm):
    """库存表单"""
    
    class Meta:
        model = Inventory
        fields = ['product', 'quantity']
        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-select',
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': '请输入商品数量'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        """初始化表单，只显示未添加的商品"""
        machine = kwargs.pop('machine', None)
        super().__init__(*args, **kwargs)
        
        if machine and not self.instance.pk:
            # 获取该售货机已添加的商品ID列表
            existing_product_ids = Inventory.objects.filter(
                machine=machine
            ).values_list('product_id', flat=True)
            
            # 过滤掉已添加的商品
            self.fields['product'].queryset = Product.objects.exclude(
                id__in=existing_product_ids
            )


class InventoryUpdateForm(forms.ModelForm):
    """库存更新表单"""
    
    class Meta:
        model = Inventory
        fields = ['quantity']
        widgets = {
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
            }),
        }
