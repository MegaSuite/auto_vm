import json
import logging
from django.conf import settings
from django.utils import timezone
import paho.mqtt.client as mqtt
from .models import Machine, Inventory, Purchase
from products.models import Product
from users.models import User

logger = logging.getLogger(__name__)

# MQTT配置
MQTT_BROKER = getattr(settings, 'MQTT_BROKER', 'localhost')
MQTT_PORT = getattr(settings, 'MQTT_PORT', 9000)
MQTT_USERNAME = getattr(settings, 'MQTT_USERNAME', 'admin')
MQTT_PASSWORD = getattr(settings, 'MQTT_PASSWORD', 'admin')
MQTT_CLIENT_ID = getattr(settings, 'MQTT_CLIENT_ID', 'vending_master')

# 主题定义
INVENTORY_UPDATE_TOPIC = "vending/machine/+/inventory/update"  # + 是通配符，表示任意机器ID
INVENTORY_REQUEST_TOPIC = "vending/machine/+/inventory/request"
MACHINE_STATUS_TOPIC = "vending/machine/+/status"
PURCHASE_EVENT_TOPIC = "vending/machine/+/purchase"
USER_PURCHASE_HISTORY_REQUEST_TOPIC = "vending/machine/+/user/+/purchase/history/request"  # 第一个+是机器ID，第二个+是用户ID

# MQTT客户端实例
client = None

def on_connect(client, userdata, flags, rc):
    """连接成功回调"""
    if rc == 0:
        logger.info("MQTT连接成功")
        # 订阅相关主题
        client.subscribe(INVENTORY_UPDATE_TOPIC)
        client.subscribe(INVENTORY_REQUEST_TOPIC)
        client.subscribe(MACHINE_STATUS_TOPIC)
        client.subscribe(PURCHASE_EVENT_TOPIC)  # 订阅购买事件主题
        client.subscribe(USER_PURCHASE_HISTORY_REQUEST_TOPIC)  # 订阅用户购买历史请求主题
    else:
        logger.error(f"MQTT连接失败，返回码：{rc}")

def on_message(client, userdata, msg):
    """消息接收回调"""
    topic = msg.topic
    payload = msg.payload.decode('utf-8')
    logger.debug(f"收到MQTT消息：{topic} - {payload}")
    
    try:
        # 从主题中提取机器ID
        topic_parts = topic.split('/')
        if len(topic_parts) >= 3:
            machine_id = topic_parts[2]
            
            # 处理库存更新消息
            if topic.endswith('/inventory/update'):
                handle_inventory_update(machine_id, payload)
                
            # 处理库存请求消息
            elif topic.endswith('/inventory/request'):
                handle_inventory_request(machine_id)
                
            # 处理机器状态更新
            elif topic.endswith('/status'):
                handle_machine_status(machine_id, payload)
                
            # 处理购买事件
            elif topic.endswith('/purchase'):
                handle_purchase_event(machine_id, payload)
                
            # 处理用户购买历史请求
            elif '/user/' in topic and topic.endswith('/purchase/history/request'):
                # 从主题中提取用户ID，格式为：vending/machine/{machine_id}/user/{user_id}/purchase/history/request
                user_id = topic_parts[4]
                handle_user_purchase_history_request(machine_id, user_id)
    except Exception as e:
        logger.error(f"处理MQTT消息时出错: {str(e)}")

def handle_inventory_update(machine_id, payload):
    """处理库存更新消息"""
    try:
        data = json.loads(payload)
        machine = Machine.objects.filter(machine_id=machine_id, is_deleted=False).first()
        
        if not machine:
            logger.warning(f"找不到售货机: {machine_id}")
            return
        
        # 更新库存
        # 期望的数据格式: [{"product_id": 1, "quantity": 10}, ...]
        if isinstance(data, list):
            for item in data:
                product_id = item.get('product_id')
                quantity = item.get('quantity')
                
                if product_id is not None and quantity is not None:
                    product = Product.objects.filter(id=product_id).first()
                    if product:
                        inventory, created = Inventory.objects.update_or_create(
                            machine=machine,
                            product=product,
                            defaults={'quantity': quantity}
                        )
                        action = "创建" if created else "更新"
                        logger.info(f"{action}库存: {machine_id} - {product.name} - {quantity}")
                    else:
                        logger.warning(f"找不到商品ID: {product_id}")
        else:
            logger.warning(f"无效的库存更新数据格式: {payload}")
            
    except json.JSONDecodeError:
        logger.error(f"无效的JSON数据: {payload}")
    except Exception as e:
        logger.error(f"处理库存更新时出错: {str(e)}")

def handle_inventory_request(machine_id):
    """处理库存请求消息，返回当前库存"""
    try:
        machine = Machine.objects.filter(machine_id=machine_id, is_deleted=False).first()
        
        if not machine:
            logger.warning(f"找不到售货机: {machine_id}")
            return
        
        # 获取该售货机的所有库存
        inventories = Inventory.objects.filter(machine=machine)
        
        # 构建库存数据
        inventory_data = []
        for inv in inventories:
            inventory_data.append({
                'product_id': inv.product.id,
                'product_name': inv.product.name,
                'quantity': inv.quantity,
                'price': float(inv.product.price)
            })
        
        # 发布库存数据
        response_topic = f"vending/machine/{machine_id}/inventory/response"
        client.publish(response_topic, json.dumps(inventory_data))
        logger.info(f"已发送库存数据到: {response_topic}")
        
    except Exception as e:
        logger.error(f"处理库存请求时出错: {str(e)}")

def handle_machine_status(machine_id, payload):
    """处理机器状态更新"""
    try:
        data = json.loads(payload)
        machine = Machine.objects.filter(machine_id=machine_id, is_deleted=False).first()
        
        if not machine:
            logger.warning(f"找不到售货机: {machine_id}")
            return
        
        # 更新机器状态
        status = data.get('status')
        if status:
            machine.status = status
            # 更新最后心跳时间
            machine.last_heartbeat = timezone.now()
            machine.save(update_fields=['status', 'last_heartbeat', 'updated_at'])
            logger.info(f"更新售货机状态: {machine_id} - {status}, 心跳时间已更新")
            
    except json.JSONDecodeError:
        logger.error(f"无效的JSON数据: {payload}")
    except Exception as e:
        logger.error(f"处理机器状态更新时出错: {str(e)}")

def handle_purchase_event(machine_id, payload):
    """处理购买事件"""
    try:
        data = json.loads(payload)
        machine = Machine.objects.filter(machine_id=machine_id, is_deleted=False).first()
        
        if not machine:
            logger.warning(f"找不到售货机: {machine_id}")
            return
        
        # 预期数据格式: {"user_id": 1, "product_id": 1, "quantity": 1}
        user_id = data.get('user_id')
        product_id = data.get('product_id')
        quantity = data.get('quantity', 1)
        
        if not all([user_id, product_id, quantity]):
            logger.warning(f"无效的购买数据: {payload}")
            return
            
        # 查找用户和商品
        user = User.objects.filter(id=user_id, is_deleted=False).first()
        product = Product.objects.filter(id=product_id).first()
        
        if not user or not product:
            logger.warning(f"找不到用户ID: {user_id} 或商品ID: {product_id}")
            return
            
        # 获取当前商品价格
        price = product.price
        
        # 创建购买记录
        purchase = Purchase.objects.create(
            user=user,
            product=product,
            machine=machine,
            quantity=quantity,
            price=price,
            total_amount=price * quantity
        )
        
        logger.info(f"创建购买记录: {purchase}")
        
        # 更新库存（减少相应数量）
        try:
            inventory = Inventory.objects.get(machine=machine, product=product)
            if inventory.quantity >= quantity:
                inventory.quantity -= quantity
                inventory.save()
                logger.info(f"库存已更新: {machine_id} - {product.name} 减少 {quantity}")
            else:
                logger.warning(f"库存不足: {machine_id} - {product.name}")
        except Inventory.DoesNotExist:
            logger.warning(f"库存记录不存在: {machine_id} - {product.name}")
            
    except json.JSONDecodeError:
        logger.error(f"无效的JSON数据: {payload}")
    except Exception as e:
        logger.error(f"处理购买事件时出错: {str(e)}")

def publish_inventory_update(machine_id, inventory_data):
    """发布库存更新到指定售货机"""
    if client and client.is_connected():
        topic = f"vending/machine/{machine_id}/inventory/update"
        client.publish(topic, json.dumps(inventory_data))
        logger.info(f"已发送库存更新到: {topic}")
    else:
        logger.warning("MQTT客户端未连接，无法发送消息")

def start_mqtt_client():
    """启动MQTT客户端"""
    global client
    
    # 创建客户端实例
    client = mqtt.Client(client_id=MQTT_CLIENT_ID)
    
    # 设置回调函数
    client.on_connect = on_connect
    client.on_message = on_message
    
    # 设置认证信息（如果有）
    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    
    # 连接到MQTT代理
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()  # 在后台线程中开始网络循环
        logger.info(f"MQTT客户端已启动，连接到 {MQTT_BROKER}:{MQTT_PORT}")
    except Exception as e:
        logger.error(f"MQTT客户端启动失败: {str(e)}")
        client = None

def stop_mqtt_client():
    """停止MQTT客户端"""
    global client
    if client:
        client.loop_stop()
        client.disconnect()
        logger.info("MQTT客户端已停止")

def handle_user_purchase_history_request(machine_id, user_id):
    """处理用户购买历史请求"""
    try:
        logger.info(f"处理用户购买历史请求: 机器ID={machine_id}, 用户ID={user_id}")
        
        # 确认机器存在
        machine = Machine.objects.filter(machine_id=machine_id, is_deleted=False).first()
        if not machine:
            logger.warning(f"找不到售货机: {machine_id}")
            return
        
        # 确认用户存在
        user = User.objects.filter(id=user_id, is_deleted=False).first()
        if not user:
            logger.warning(f"找不到用户: {user_id}")
            return
        
        # 获取该用户的所有购买记录
        purchases = Purchase.objects.filter(user=user).order_by('-timestamp')
        
        # 构建购买历史数据
        purchase_history = []
        for purchase in purchases:
            purchase_history.append({
                'purchase_id': purchase.id,
                'product_id': purchase.product.id,
                'product_name': purchase.product.name,
                'machine_id': purchase.machine.machine_id,
                'machine_address': purchase.machine.address,
                'quantity': purchase.quantity,
                'price': float(purchase.price),
                'total_amount': float(purchase.total_amount),
                'timestamp': purchase.timestamp.isoformat()
            })
        
        # 发布购买历史数据
        response_topic = f"vending/machine/{machine_id}/user/{user_id}/purchase/history/response"
        client.publish(response_topic, json.dumps(purchase_history))
        logger.info(f"已发送用户购买历史数据到: {response_topic}, 共{len(purchase_history)}条记录")
        
    except Exception as e:
        logger.error(f"处理用户购买历史请求时出错: {str(e)}")
