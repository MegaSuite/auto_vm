```markdown
# 智能售货机系统 - Slave节点

## 简介
这是智能售货机系统的Slave节点应用程序，负责售货机终端的用户登录、注册和删除等功能。

## 运行要求
- Python 3.8或更高版本
- 需要创建虚拟环境并安装依赖

## 如何运行

### 安装依赖
```bash
# 创建并激活虚拟环境（必须）
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或者在Windows上:
# .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 运行应用
```bash
# 确保已激活虚拟环境
source .venv/bin/activate  # Linux/Mac
# 或者在Windows上:
# .venv\Scripts\activate

# 运行程序
python main.py
```

### 快速启动脚本

#### Windows系统
双击`run.bat`文件或在命令提示符中运行:
```
run.bat
```

#### Linux/Mac系统
在终端中运行:
```
./run.sh
```

## 配置
应用程序运行时会读取同目录下的`config.ini`文件，您可以根据需要修改以下配置:

```ini
[Machine]
machine_id = VM001  # 售货机ID
address = Default Location  # 售货机位置

[MQTT]
broker = localhost  # MQTT服务器地址
port = 9000  # MQTT服务器端口
username = admin  # MQTT用户名
password = admin  # MQTT密码
client_id = vending_slave  # MQTT客户端ID

[Master]
api_url = http://localhost:8000/api  # Master节点API地址
```

## 功能说明
- 用户登录：使用手机号登录
- 用户注册：注册新用户
- 用户删除：删除现有用户
- 售货机状态监控
- 商品展示：通过MQTT协议获取并显示售货机中可用的商品，包括名称、库存数量和价格
- 商品购买：已登录用户可以购买商品，购买事件通过MQTT发送至管理后台
- 购买历史：显示当前登录用户的所有购买记录

## 最近更新

### 轻量级浮窗通知
- 添加了轻量级浮窗通知（Toast Notification）系统，替代部分非必要的确认弹窗
- 使用轻量级浮窗通知的场景：
  - 登录成功提示
  - 注销成功提示
  - 注册成功提示
  - 账户删除成功提示
  - 售货机状态变更提示
  - 登录要求提示
  - 商品缺货提示
  - 购买成功提示
- 错误信息和需要用户确认的操作仍使用传统弹窗
- 轻量级浮窗通知优点：
  - 不阻塞用户操作
  - 自动消失，无需用户点击确认
  - 更现代化的UI体验
  - 不同类型的通知使用不同的颜色区分
```
