from django.db import models
from django.core.validators import RegexValidator

# Create your models here.

class User(models.Model):
    """
    User model for the vending machine management system
    """
    phone_regex = RegexValidator(
        regex=r'^\d{11}$',
        message="Phone number must be 11 digits."
    )
    
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=100)
    phone = models.CharField(
        max_length=11, 
        validators=[phone_regex], 
        unique=True
    )
    created_time = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    
    def __str__(self):
        return self.username
