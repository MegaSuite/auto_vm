from django.db import models
from io import BytesIO
from PIL import Image
from django.core.files.base import ContentFile

class Product(models.Model):
    """
    Product model for storing product information in the vending machine management system.
    """
    name = models.CharField(max_length=100, verbose_name="Product Name")
    category = models.CharField(max_length=50, verbose_name="Category")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Price")
    description = models.TextField(blank=True, null=True, verbose_name="Description")
    image = models.BinaryField(blank=True, null=True, verbose_name="Product Image", editable=True)
    image_filename = models.CharField(max_length=255, blank=True, null=True, verbose_name="Image Filename")
    image_content_type = models.CharField(max_length=100, blank=True, null=True, verbose_name="Image Content Type")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ['-created_at']
