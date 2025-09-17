from django.db import models
from django.utils import timezone
from products.models import Product
from users.models import User


class Notification(models.Model):
    """机器状态通知模型"""
    NOTIFICATION_TYPE_CHOICES = [
        ('online', '上线'),
        ('offline', '离线'),
    ]
    
    machine_id = models.CharField(
        max_length=50, 
        verbose_name="售货机ID"
    )
    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPE_CHOICES,
        verbose_name="通知类型"
    )
    message = models.CharField(
        max_length=255,
        verbose_name="通知消息"
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="创建时间"
    )
    is_read = models.BooleanField(
        default=False, 
        verbose_name="是否已读"
    )
    
    class Meta:
        verbose_name = "通知"
        verbose_name_plural = "通知管理"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.machine_id} - {self.get_notification_type_display()} - {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}"


class Machine(models.Model):
    """售货机模型"""
    machine_id = models.CharField(
        max_length=50, 
        unique=True, 
        verbose_name="售货机ID",
        help_text="售货机的唯一标识符"
    )
    address = models.CharField(
        max_length=200, 
        verbose_name="安装地址",
        help_text="售货机的安装位置地址"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('active', '在线'),
            ('inactive', '离线'),
            ('maintenance', '维护中'),
            ('error', '故障'),
        ],
        default='inactive',
        verbose_name="状态"
    )
    last_heartbeat = models.DateTimeField(
        null=True, 
        blank=True, 
        verbose_name="最后心跳时间"
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="注册时间"
    )
    updated_at = models.DateTimeField(
        auto_now=True, 
        verbose_name="更新时间"
    )
    is_deleted = models.BooleanField(
        default=False, 
        verbose_name="已删除"
    )
    description = models.TextField(
        blank=True, 
        null=True, 
        verbose_name="描述",
        help_text="售货机的额外描述信息"
    )

    class Meta:
        verbose_name = "售货机"
        verbose_name_plural = "售货机管理"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.machine_id} - {self.address}"

    def delete(self, using=None, keep_parents=False):
        """软删除"""
        self.is_deleted = True
        self.save()

    def restore(self):
        """恢复已删除的售货机"""
        self.is_deleted = False
        self.save()

    @property
    def is_online(self):
        """判断售货机是否在线"""
        if not self.last_heartbeat:
            return False
        # 如果超过5分钟没有心跳，认为离线
        return (timezone.now() - self.last_heartbeat).seconds < 300


class Inventory(models.Model):
    """售货机库存模型"""
    machine = models.ForeignKey(
        Machine, 
        on_delete=models.CASCADE, 
        related_name='inventories',
        verbose_name="售货机"
    )
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='inventories',
        verbose_name="商品"
    )
    quantity = models.PositiveIntegerField(
        default=0, 
        verbose_name="数量",
        help_text="商品在该售货机中的库存数量"
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="创建时间"
    )
    updated_at = models.DateTimeField(
        auto_now=True, 
        verbose_name="更新时间"
    )

    class Meta:
        verbose_name = "库存"
        verbose_name_plural = "库存管理"
        unique_together = ('machine', 'product')  # 每台售货机对每个商品只有一条库存记录
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.machine.machine_id} - {self.product.name} ({self.quantity})"


class Purchase(models.Model):
    """购买记录模型"""
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='purchases',
        verbose_name="用户"
    )
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='purchases',
        verbose_name="商品"
    )
    machine = models.ForeignKey(
        Machine, 
        on_delete=models.CASCADE, 
        related_name='purchases',
        verbose_name="售货机"
    )
    quantity = models.PositiveIntegerField(
        default=1, 
        verbose_name="购买数量"
    )
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        verbose_name="购买单价"
    )
    total_amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        verbose_name="总金额"
    )
    timestamp = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="购买时间"
    )

    class Meta:
        verbose_name = "购买记录"
        verbose_name_plural = "购买记录管理"
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user.username} - {self.product.name} - {self.quantity} - ¥{self.total_amount}"
    
    def save(self, *args, **kwargs):
        """计算总金额"""
        if not self.total_amount:
            self.total_amount = self.price * self.quantity
        super().save(*args, **kwargs)
