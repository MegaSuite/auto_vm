from django import forms
from .models import User


class UserForm(forms.ModelForm):
    """用户表单"""
    
    class Meta:
        model = User
        fields = ['username', 'phone']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入用户名'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入11位手机号'
            }),
        }


class UserSearchForm(forms.Form):
    """用户搜索表单"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '搜索用户名或手机号...'
        })
    )
    status = forms.ChoiceField(
        required=False,
        choices=[('', '全部状态'), ('active', '正常'), ('deleted', '已删除')],
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
