# 智能售货机管理系统

基于Django和MQTT协议的智能售货机管理系统，分为Master（管理后台）和Slave（售货机节点）两大核心模块。

## 项目结构

- `master/`: 管理后台模块
- `slave/`: 售货机节点模块

## Master模块

### 功能

- 用户管理：注册、软删除用户
- 使用SQLite数据库存储数据
- 现代化仪表盘界面和RESTful API接口

### 仪表盘界面

- 访问 http://localhost:8000/ 进入系统控制面板
- 侧边栏导航，便于扩展更多功能模块
- 用户管理功能：查看列表、添加、编辑、删除和恢复
- Django Admin: http://localhost:8000/admin/

### API接口

- `POST /api/user/register`: 用户注册
  - 请求体：`{ "username": "...", "phone": "..." }`
  - 返回：用户信息或错误信息

- `PUT /api/user/delete/{id}`: 用户软删除
  - 返回：204状态码（无内容）
  
- `GET /api/user/count/`: 获取用户数量
  - 返回：`{ "count": 数量 }`

## 使用方法

### 安装依赖

```bash
cd master
# 创建并激活虚拟环境（可选）
python -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 运行服务

```bash
cd master
source .venv/bin/activate
python manage.py runserver 0.0.0.0:8000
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
