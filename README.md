````markdown
# 智能售货机管理系统

基于Django和MQTT协议的智能售货机管理系统，分为Master（管理后台）和Slave（售货机节点）两大核心模块。

## 项目结构

- `master/`: 管理后台模块
- `slave/`: 售货机节点模块

## Master模块

### 功能

- 用户管理：注册、软删除用户
- 售货机管理：注册、查看、编辑、删除售货机
- 商品管理：添加、编辑、删除商品
- 库存管理：对每台售货机添加、编辑、删除商品库存
- 购买记录管理：记录所有销售情况，通过MQTT接收售货机的销售事件
- MQTT通信：通过MQTT协议与售货机节点进行通信，实时更新库存
- 使用SQLite数据库存储数据
- 现代化仪表盘界面和RESTful API接口

### 仪表盘界面

- 访问 http://localhost:8001/ 进入系统控制面板
- 侧边栏导航，便于扩展更多功能模块
- 用户管理功能：查看列表、添加、编辑、删除和恢复
- 售货机管理：查看列表、添加、编辑、删除售货机
- 库存管理：在售货机详情页可进入库存管理页面
- 销售记录：查看所有购买记录、查看详情
- Django Admin: http://localhost:8001/admin/

### API接口

#### 用户相关

- `POST /api/user/register`: 用户注册
  - 请求体：`{ "username": "...", "phone": "..." }`
  - 返回：用户信息或错误信息

- `PUT /api/user/delete/{id}`: 用户软删除
  - 返回：204状态码（无内容）
  
- `GET /api/user/count/`: 获取用户数量
  - 返回：`{ "count": 数量 }`

#### 售货机相关

- `GET /machines/api/count/`: 获取售货机数量
  - 返回：`{ "total_count": 总数量, "online_count": 在线数量, "offline_count": 离线数量 }`

#### MQTT库存管理

- `POST /machines/api/mqtt/inventory/update/`: 更新库存并通过MQTT发送到售货机
  - 请求体：`{ "machine_id": "...", "inventory": [{"product_id": 1, "quantity": 10}, ...] }`
  - 返回：更新结果

- `GET /machines/api/mqtt/inventory/request/{machine_id}/`: 请求特定售货机的库存信息
  - 返回：库存列表和请求确认

### MQTT通信协议

系统使用MQTT协议实现Master和Slave节点之间的通信。主要主题如下：

- `vending/machine/{machine_id}/inventory/update`: 更新库存
- `vending/machine/{machine_id}/inventory/request`: 请求库存
- `vending/machine/{machine_id}/inventory/response`: 响应库存请求
- `vending/machine/{machine_id}/status`: 更新售货机状态
- `vending/machine/{machine_id}/purchase`: 购买事件
- `vending/machine/{machine_id}/user/{user_id}/purchase/history/request`: 请求用户购买历史
- `vending/machine/{machine_id}/user/{user_id}/purchase/history/response`: 响应用户购买历史请求

#### 库存更新消息格式

```json
[
  {
    "product_id": 1,
    "quantity": 10
  },
  {
    "product_id": 2,
    "quantity": 5
  }
]
```

#### 状态更新消息格式

```json
{
  "status": "active",
  "timestamp": "2025-09-06T14:30:00"
}
```

#### 购买事件消息格式

```json
{
  "user_id": 1,
  "product_id": 2,
  "quantity": 1
}
```

#### 用户购买历史响应消息格式

```json
[
  {
    "purchase_id": 1,
    "product_id": 2,
    "product_name": "可乐",
    "machine_id": "VM001",
    "machine_address": "北京市海淀区中关村大街1号",
    "quantity": 1,
    "price": 5.00,
    "total_amount": 5.00,
    "timestamp": "2025-09-10T14:30:00"
  }
]
```

## 使用方法

### 安装依赖

```bash
# Master 部分
cd master
# 创建并激活虚拟环境（必须）
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或者在Windows上:
# .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# Slave 部分
cd ../slave
# 创建并激活虚拟环境（必须）
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或者在Windows上:
# .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 运行服务

```bash
# 运行 Master
cd master
source .venv/bin/activate  # Linux/Mac
# 或者在Windows上:
# .venv\Scripts\activate
python manage.py runserver 0.0.0.0:8001

# 在另一个终端运行 Slave
cd slave
source .venv/bin/activate  # Linux/Mac
# 或者在Windows上:
# .venv\Scripts\activate
python main.py
```

### 数据库迁移

```bash
python manage.py makemigrations
python manage.py migrate
```

### 创建管理员账户

```bash
python manage.py createsuperuser
```

## 技术栈

- Django 4.2.7
- Django REST Framework 3.14.0
- Bootstrap 5 (前端界面)
- MQTT (paho-mqtt 2.1.0)
- SQLite数据库

## 售货机库存管理

每台售货机的库存管理功能允许管理员：

1. 查看该售货机中所有商品的库存情况
2. 添加新商品到售货机并设置初始库存
3. 编辑现有商品的库存数量
4. 从售货机中移除商品

库存变更将通过MQTT协议实时同步到售货机节点。

## 测试MQTT功能

可以使用mosquitto_pub工具模拟售货机节点发送消息：

```bash
# 更新库存
mosquitto_pub -h localhost -t "vending/machine/VM001/inventory/update" -m '[{"product_id": 1, "quantity": 10}]'

# 请求库存
mosquitto_pub -h localhost -t "vending/machine/VM001/inventory/request" -m '{"request": "inventory"}'

# 更新状态
mosquitto_pub -h localhost -t "vending/machine/VM001/status" -m '{"status": "active"}'
```

````
