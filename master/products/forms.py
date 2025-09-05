from django import forms
from .models import Product
from PIL import Image
from io import BytesIO

class ProductForm(forms.ModelForm):
    image_upload = forms.ImageField(required=False, label="Product Image",
                           help_text="Upload an image for the product")
    
    class Meta:
        model = Product
        fields = ['name', 'category', 'price', 'description']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add bootstrap classes to form fields
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
    
    def save(self, commit=True):
        product = super().save(commit=False)
        
        image_file = self.cleaned_data.get('image_upload')
        if image_file:
            # Process and compress the image
            img = Image.open(image_file)
            
            # Convert to RGB if needed (in case of PNG with transparency)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Resize if needed (max width or height of 800px)
            max_size = 800
            if img.width > max_size or img.height > max_size:
                img.thumbnail((max_size, max_size))
            
            # Compress the image
            output = BytesIO()
            img.save(output, format='JPEG', quality=85)
            compressed_image = output.getvalue()
            
            # Store image data and metadata
            product.image = compressed_image
            product.image_filename = image_file.name
            product.image_content_type = 'image/jpeg'
        
        if commit:
            product.save()
        
        return product


class ProductSearchForm(forms.Form):
    """商品搜索表单"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '搜索商品名称或类别...'
        })
    )
    category = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '筛选类别...'
        })
    )
