from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0002_product_image_product_image_content_type_and_more'),
        ('users', '0001_initial'),
        ('machines', '0002_inventory'),
    ]

    operations = [
        migrations.CreateModel(
            name='Purchase',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='购买数量')),
                ('price', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='购买单价')),
                ('total_amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='总金额')),
                ('timestamp', models.DateTimeField(auto_now_add=True, verbose_name='购买时间')),
                ('machine', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='purchases', to='machines.machine', verbose_name='售货机')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='purchases', to='products.product', verbose_name='商品')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='purchases', to='users.user', verbose_name='用户')),
            ],
            options={
                'verbose_name': '购买记录',
                'verbose_name_plural': '购买记录管理',
                'ordering': ['-timestamp'],
            },
        ),
    ]
