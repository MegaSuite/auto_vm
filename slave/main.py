import sys
import os
import logging
import tkinter as tk
from tkinter import ttk, messagebox
import io
import json
from PIL import Image, ImageTk
import threading
import time
import paho.mqtt.client as mqtt
from config_manager import ConfigManager
from mqtt_client import MQTTClient
from api_client import APIClient
from user_manager import UserManager
from toast_notification import show_toast

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("vending_slave.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ModernUI:
    """现代UI主题设置"""
    # 主色调
    PRIMARY_COLOR = "#3498db"  # 蓝色
    PRIMARY_DARK = "#2980b9"   # 深蓝色
    SECONDARY_COLOR = "#2ecc71"  # 绿色
    SECONDARY_DARK = "#27ae60"   # 深绿色
    ACCENT_COLOR = "#e74c3c"  # 红色
    ACCENT_DARK = "#c0392b"    # 深红色
    WARNING_COLOR = "#f39c12"  # 橙色
    WARNING_DARK = "#d35400"   # 深橙色
    
    # 中性色调
    DARK = "#2c3e50"  # 深蓝灰色
    LIGHT = "#ecf0f1"  # 浅灰色
    BG_COLOR = "#f5f5f5"  # 背景色
    CARD_BG = "#ffffff"  # 卡片背景色
    
    # 字体设置
    FONT_FAMILY = "Helvetica"
    FONT_SIZES = {
        "small": 9,
        "default": 10,
        "medium": 11,
        "large": 12,
        "xlarge": 14,
        "title": 16
    }
    
    # 边距和圆角
    PADDING = 10
    CORNER_RADIUS = 10  # 注意：需要自定义框架实现圆角
    
    # 边框和阴影
    BORDER_WIDTH = 1
    BORDER_COLOR = "#e0e0e0"
    
    @classmethod
    def setup_styles(cls):
        """设置应用程序样式"""
        style = ttk.Style()
        
        # 配置通用样式
        style.configure("TFrame", background=cls.BG_COLOR)
        style.configure("TLabel", background=cls.BG_COLOR, foreground=cls.DARK, font=(cls.FONT_FAMILY, cls.FONT_SIZES["default"]))
        style.configure("TButton", 
                      font=(cls.FONT_FAMILY, cls.FONT_SIZES["default"]),
                      background=cls.DARK,  # 默认按钮使用深色背景
                      foreground="white")   # 默认使用白色文字
        style.map("TButton",
                background=[("active", "#3a4d61"), ("pressed", "#1c2e40")],
                foreground=[("active", "white"), ("pressed", "white")])
        style.configure("TEntry", font=(cls.FONT_FAMILY, cls.FONT_SIZES["default"]))
        
        # 配置标题标签
        style.configure("Title.TLabel", 
                      font=(cls.FONT_FAMILY, cls.FONT_SIZES["title"], "bold"), 
                      foreground=cls.PRIMARY_COLOR)
        
        # 配置主要按钮
        style.configure("Primary.TButton", 
                      background=cls.PRIMARY_COLOR, 
                      foreground="white")
        style.map("Primary.TButton",
                background=[("active", "#2980b9"), ("pressed", "#1a6ea8")],
                foreground=[("active", "white"), ("pressed", "white")])
        
        # 配置成功按钮
        style.configure("Success.TButton", 
                      background=cls.SECONDARY_COLOR, 
                      foreground="white")
        style.map("Success.TButton",
                background=[("active", "#27ae60"), ("pressed", "#1d8348")],
                foreground=[("active", "white"), ("pressed", "white")])
        
        # 配置危险按钮
        style.configure("Danger.TButton", 
                      background=cls.ACCENT_COLOR, 
                      foreground="white")
        style.map("Danger.TButton",
                background=[("active", "#c0392b"), ("pressed", "#a5281c")],
                foreground=[("active", "white"), ("pressed", "white")])
        
        # 配置警告按钮
        style.configure("Warning.TButton", 
                      background=cls.WARNING_COLOR, 
                      foreground="white")
        style.map("Warning.TButton",
                background=[("active", "#d35400"), ("pressed", "#b34600")],
                foreground=[("active", "white"), ("pressed", "white")])
        
        # 配置卡片框架
        style.configure("Card.TFrame", 
                      background=cls.CARD_BG, 
                      borderwidth=cls.BORDER_WIDTH, 
                      relief="solid")
        
        # 配置推荐产品卡片
        style.configure("Recommended.TFrame", 
                      background="#e8f4fc", 
                      borderwidth=cls.BORDER_WIDTH, 
                      relief="solid")
        
        # 配置LabelFrame
        style.configure("TLabelframe", 
                      background=cls.BG_COLOR, 
                      borderwidth=cls.BORDER_WIDTH, 
                      relief="groove")
        style.configure("TLabelframe.Label", 
                      background=cls.BG_COLOR, 
                      foreground=cls.PRIMARY_COLOR, 
                      font=(cls.FONT_FAMILY, cls.FONT_SIZES["medium"], "bold"))
        
        # 配置树状视图
        style.configure("Treeview", 
                      background=cls.CARD_BG, 
                      fieldbackground=cls.CARD_BG, 
                      foreground=cls.DARK)
        style.configure("Treeview.Heading", 
                      font=(cls.FONT_FAMILY, cls.FONT_SIZES["medium"], "bold"), 
                      background=cls.PRIMARY_COLOR, 
                      foreground=cls.DARK)
        style.map("Treeview",
                background=[("selected", cls.PRIMARY_COLOR)],
                foreground=[("selected", "white")])
                
        # 配置下拉菜单
        style.configure("TCombobox", 
                      font=(cls.FONT_FAMILY, cls.FONT_SIZES["default"]))
                      
        # 配置分隔符
        style.configure("TSeparator", 
                      background=cls.BORDER_COLOR)
                      
        return style

class RoundedFrame(tk.Canvas):
    """自定义圆角框架组件"""
    def __init__(self, parent, bg_color=ModernUI.CARD_BG, corner_radius=ModernUI.CORNER_RADIUS, border_width=0, border_color=None, **kwargs):
        super().__init__(parent, bg=ModernUI.BG_COLOR, highlightthickness=0, **kwargs)
        self.corner_radius = corner_radius
        self.border_width = border_width
        
        if border_color is None:
            self.border_color = bg_color
        else:
            self.border_color = border_color
            
        self.bg_color = bg_color
        
        # 创建圆角矩形
        self.rect_id = None
        
        # 绑定事件以便在调整大小时重绘
        self.bind("<Configure>", self._on_configure)
        
    def _on_configure(self, event):
        self.delete("all")
        width, height = event.width, event.height
        
        # 先绘制边框（如果有）
        if self.border_width > 0:
            border_rect = self.create_rounded_rect(0, 0, width, height, self.corner_radius, self.border_color)
            
        # 再绘制内部填充区域
        inner_rect = self.create_rounded_rect(
            self.border_width, 
            self.border_width, 
            width - self.border_width, 
            height - self.border_width, 
            self.corner_radius - self.border_width,
            self.bg_color
        )
        
    def create_rounded_rect(self, x1, y1, x2, y2, radius, color):
        """创建圆角矩形"""
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1
        ]
        
        return self.create_polygon(points, smooth=True, fill=color, outline="")

class ModernButton(tk.Button):
    """自定义现代风格按钮，完全控制背景和前景色"""
    def __init__(self, parent, text="", command=None, width=None, style="default", **kwargs):
        # 根据样式确定颜色
        if style == "primary":
            bg_color = ModernUI.PRIMARY_COLOR
            active_bg = ModernUI.PRIMARY_DARK
        elif style == "success":
            bg_color = ModernUI.SECONDARY_COLOR
            active_bg = ModernUI.SECONDARY_DARK
        elif style == "danger":
            bg_color = ModernUI.ACCENT_COLOR
            active_bg = ModernUI.ACCENT_DARK
        elif style == "warning":
            bg_color = ModernUI.WARNING_COLOR
            active_bg = ModernUI.WARNING_DARK
        else:
            bg_color = ModernUI.DARK
            active_bg = "#3a4d61"
            
        # 计算按钮宽度
        button_width = width if width is not None else 15
            
        # 设置基本样式
        super().__init__(
            parent,
            text=text,
            command=command,
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["default"]),
            bg=bg_color,
            fg="white",
            activebackground=active_bg,
            activeforeground="white",
            relief="flat",
            bd=0,
            padx=10,
            pady=5,
            width=button_width,
            cursor="hand2",
            **kwargs
        )
        
        # 绑定悬停事件来创建更好的视觉效果
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        
    def _on_enter(self, event):
        """鼠标进入按钮区域"""
        if not self["state"] == "disabled":
            self.config(bg=self["activebackground"])
            
    def _on_leave(self, event):
        """鼠标离开按钮区域"""
        if not self["state"] == "disabled":
            original_bg = self._get_original_bg()
            self.config(bg=original_bg)
            
    def _get_original_bg(self):
        """根据当前样式获取原始背景色"""
        if self["activebackground"] == ModernUI.PRIMARY_DARK:
            return ModernUI.PRIMARY_COLOR
        elif self["activebackground"] == ModernUI.SECONDARY_DARK:
            return ModernUI.SECONDARY_COLOR
        elif self["activebackground"] == ModernUI.ACCENT_DARK:
            return ModernUI.ACCENT_COLOR
        elif self["activebackground"] == ModernUI.WARNING_DARK:
            return ModernUI.WARNING_COLOR
        else:
            return ModernUI.DARK
            
    def disable(self):
        """禁用按钮"""
        self.config(state="disabled", bg="#9e9e9e", fg="#e0e0e0")
        
    def enable(self):
        """启用按钮"""
        self.config(state="normal", bg=self._get_original_bg(), fg="white")

class ProductCard(ttk.Frame):
    """自定义产品卡片组件"""
    def __init__(self, parent, product, is_recommended=False, purchase_command=None, **kwargs):
        self.is_recommended = is_recommended
        
        # 根据是否推荐选择不同样式
        card_style = "Recommended.TFrame" if is_recommended else "Card.TFrame"
        super().__init__(parent, style=card_style, padding=8, **kwargs)
        
        self.product = product
        self.purchase_command = purchase_command
        self.product_images = []  # 保存图片引用
        
        self._create_card_content()
        
    def _create_card_content(self):
        """创建卡片内容"""
        # 如果是推荐产品，添加推荐标签
        if self.is_recommended:
            recommend_frame = ttk.Frame(self, style="Recommended.TFrame")
            recommend_frame.pack(fill=tk.X, pady=(0, 5))
            
            recommend_label = ttk.Label(
                recommend_frame, 
                text="推荐产品", 
                font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["small"], "bold"),
                foreground=ModernUI.PRIMARY_COLOR,
                background="#e8f4fc"
            )
            recommend_label.pack(side=tk.LEFT)
        
        # 创建图片容器
        img_container = ttk.Frame(self, width=140, height=140)
        img_container.pack(fill=tk.X, padx=5, pady=5)
        img_container.pack_propagate(False)  # 防止子组件影响容器大小
        
        # 创建占位图像
        placeholder_img = self._create_placeholder_image(140, 140)
        self.image_label = ttk.Label(img_container, image=placeholder_img, background=ModernUI.CARD_BG)
        self.image_label.pack(fill=tk.BOTH, expand=True)
        self.product_images.append(placeholder_img)  # 保持引用以防止垃圾回收
        
        # 创建分隔线
        separator = ttk.Separator(self, orient="horizontal")
        separator.pack(fill=tk.X, padx=5, pady=5)
        
        # 创建产品信息区域
        info_frame = ttk.Frame(self)
        info_frame.pack(fill=tk.X, expand=True, padx=5)
        
        # 产品名称 - 使用自定义标题样式
        name_label = ttk.Label(
            info_frame, 
            text=self.product["product_name"], 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"], "bold"), 
            wraplength=150,
            anchor="center",
            justify="center"
        )
        name_label.pack(fill=tk.X, pady=(2, 5))
        
        # 产品价格 - 突出显示
        price_text = f"¥{self.product['price']:.2f}"
        price_label = ttk.Label(
            info_frame, 
            text=price_text, 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        price_label.pack(anchor=tk.CENTER, pady=(0, 5))
        
        # 库存信息 - 使用小字体
        quantity_text = f"库存: {self.product['quantity']}"
        quantity_color = ModernUI.DARK if self.product['quantity'] > 5 else ModernUI.WARNING_COLOR if self.product['quantity'] > 0 else ModernUI.ACCENT_COLOR
        quantity_label = ttk.Label(
            info_frame, 
            text=quantity_text, 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["small"]),
            foreground=quantity_color
        )
        quantity_label.pack(anchor=tk.CENTER, pady=(0, 10))
        
        # 购买按钮 - 使用主要按钮样式
        btn_style = "primary" if self.product['quantity'] > 0 else "default"
        purchase_btn = ModernButton(
            info_frame, 
            text="购 买", 
            command=self.purchase_command,
            style=btn_style,
            width=15
        )
        purchase_btn.pack(anchor=tk.CENTER, pady=(0, 5))
        
        # 禁用没有库存的按钮
        if self.product['quantity'] <= 0:
            purchase_btn.disable()
    
    def _create_placeholder_image(self, width, height):
        """创建占位图像"""
        placeholder = Image.new('RGB', (width, height), color='#f0f0f0')
        return ImageTk.PhotoImage(placeholder)
    
    def update_image(self, photo_image):
        """更新产品图像"""
        self.product_images.append(photo_image)
        self.image_label.configure(image=photo_image)
        
class VendingMachineApp:
    def __init__(self, root):
        self.root = root
        self.root.title("自动售货机 - 客户端")
        self.root.geometry("1400x700")  # 更大的窗口尺寸
        
        # 配置窗口背景色
        self.root.configure(bg=ModernUI.BG_COLOR)
        
        # 应用现代UI样式
        self.style = ModernUI.setup_styles()
        
        # Load configuration
        self.config_manager = ConfigManager()
        
        # Initialize API client
        self.api_client = APIClient(self.config_manager.get_master_api_url())
        
        # Initialize MQTT client
        self.mqtt_client = MQTTClient(
            self.config_manager.get_mqtt_config(),
            self.config_manager.get_machine_id(),
            self.api_client
        )
        
        # Set callback for inventory updates
        self.mqtt_client.set_inventory_callback(self.handle_inventory_update)
        
        # Set callback for purchase history
        self.mqtt_client.set_purchase_history_callback(self.handle_purchase_history_update)
        
        # Set callback for status commands
        self.mqtt_client.set_status_command_callback(self.handle_status_command)
        
        # Initialize user manager
        self.user_manager = UserManager(self.api_client)
        
        # Store purchased product IDs for recommendation
        self.purchased_product_ids = set()
        
        # Machine status
        self.machine_id = self.config_manager.get_machine_id()
        self.address = self.config_manager.get_machine_address()
        print(f"Machine ID: {self.machine_id}, Address: {self.address}")
        
        # Create main frame
        self.main_frame = ttk.Frame(self.root, padding="10", style="TFrame")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create the user interface
        self.create_user_interface()
        
        # Products data
        self.products = []
        
        # Connect to MQTT broker
        connection_success = self.mqtt_client.connect()
        logger.info(f"MQTT connection result: {connection_success}")
        
        # Set window title with machine ID
        self.root.title(f"智能售货机 - {self.machine_id}")
        
        # Send initial status
        self.mqtt_client.publish_status("active")
        
        # Request products via MQTT after a short delay to ensure connection is stable
        self.root.after(1500, self.load_products)
        
        # Setup periodic status reporting (every 5 seconds)
        self.setup_periodic_status_reporting()
        
        # Setup on close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def create_user_interface(self):
        """创建用户界面"""
        main_frame = ttk.Frame(self.main_frame, style="TFrame")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左右两个主面板
        left_panel = ttk.Frame(main_frame, style="TFrame")
        right_panel = ttk.Frame(main_frame, style="TFrame")
        
        # 使用grid布局，左面板占60%，右面板占40%
        left_panel.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        main_frame.columnconfigure(0, weight=6)  # 左侧占比60%
        main_frame.columnconfigure(1, weight=4)  # 右侧占比40%
        main_frame.rowconfigure(0, weight=1)
        
        # === 右面板：机器信息与用户管理 ===
        # 机器信息框架
        machine_frame = ttk.LabelFrame(right_panel, text="售货机信息", padding="15")
        machine_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 机器 ID
        ttk.Label(machine_frame, text="设备 ID:", font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"])).grid(row=0, column=0, sticky=tk.W, pady=8)
        ttk.Label(machine_frame, text=self.machine_id, font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"], "bold")).grid(row=0, column=1, sticky=tk.W, pady=8)
        
        # 机器位置
        ttk.Label(machine_frame, text="位置:", font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"])).grid(row=1, column=0, sticky=tk.W, pady=8)
        ttk.Label(machine_frame, text=self.address, font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"], "bold")).grid(row=1, column=1, sticky=tk.W, pady=8)
        
        # 状态显示（只读）
        ttk.Label(machine_frame, text="状态:", font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"])).grid(row=2, column=0, sticky=tk.W, pady=8)
        self.status_var = tk.StringVar(value="active")
        self.status_label = ttk.Label(
            machine_frame, 
            textvariable=self.status_var,
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        self.status_label.grid(row=2, column=1, sticky=tk.W, pady=8)
        
        # 创建用户管理容器
        self.user_container_frame = ttk.LabelFrame(right_panel, text="用户管理", padding="15")
        self.user_container_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=15)
        
        # ===== 第一层：认证按钮 =====
        # 创建登录和注册按钮框架
        self.auth_buttons_frame = ttk.Frame(self.user_container_frame)
        self.auth_buttons_frame.pack(fill=tk.X, padx=10, pady=20)
        
        # 登录按钮
        login_btn = ModernButton(
            self.auth_buttons_frame, 
            text="用户登录", 
            command=self.show_login_popup, 
            width=20,
            style="primary"
        )
        login_btn.pack(side=tk.LEFT, padx=10, pady=10)
        
        # 注册按钮
        register_btn = ModernButton(
            self.auth_buttons_frame, 
            text="用户注册", 
            command=self.show_register_popup, 
            width=20,
            style="success"
        )
        register_btn.pack(side=tk.RIGHT, padx=10, pady=10)
        
        # ===== 第二层：用户信息显示 =====
        # 用户信息显示（初始隐藏）
        self.info_frame = ttk.Frame(self.user_container_frame)
        # 不要立即打包 - 登录/注册后显示
        
        self.current_user_label = ttk.Label(
            self.info_frame, 
            text="未登录", 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        self.current_user_label.pack(pady=15)
        
        # 用户操作按钮框架
        self.user_action_frame = ttk.Frame(self.info_frame)
        self.user_action_frame.pack(pady=10)
        
        # 添加购买历史按钮
        self.history_btn = ModernButton(
            self.user_action_frame, 
            text="购买历史", 
            command=self.show_purchase_history,
            style="primary",
            width=20
        )
        self.history_btn.pack(fill=tk.X, padx=5, pady=10)
        
        # 创建注销按钮框架
        self.logout_frame = ttk.Frame(self.info_frame)
        self.logout_frame.pack(pady=15)
        
        # 添加注销按钮
        self.logout_btn = ModernButton(
            self.logout_frame, 
            text="退出登录", 
            command=self.logout_user,
            style="warning",
            width=12
        )
        self.logout_btn.pack(side=tk.LEFT, padx=10, pady=5)
        
        # 添加删除按钮
        self.delete_btn = ModernButton(
            self.logout_frame, 
            text="删除账户", 
            command=self.delete_user, 
            style="danger",
            width=12
        )
        self.delete_btn.pack(side=tk.LEFT, padx=10, pady=5)
        
        # ===== 第三层：购买历史 =====
        # 购买历史显示（初始隐藏）
        self.history_frame = ttk.Frame(self.user_container_frame)
        # 不要立即打包 - 点击"购买历史"时显示
        
        # 添加带有返回按钮的标题
        history_header_frame = ttk.Frame(self.history_frame)
        history_header_frame.pack(fill=tk.X, padx=5, pady=10)
        
        # 返回按钮
        back_btn = ModernButton(
            history_header_frame, 
            text="返回用户信息", 
            command=self.back_to_user_info,
            style="primary"
        )
        back_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # 历史标签
        history_label = ttk.Label(
            history_header_frame, 
            text="您的购买历史", 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        history_label.pack(side=tk.LEFT, padx=20, pady=5)
        
        # 创建购买历史框架与树状视图
        purchase_tree_frame = ttk.Frame(self.history_frame)
        purchase_tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 添加购买历史树状视图
        self.purchase_history_tree = ttk.Treeview(
            purchase_tree_frame, 
            columns=("product", "quantity", "price", "total", "date"),
            show="headings"
        )
        
        # 定义列
        self.purchase_history_tree.heading("product", text="产品名称")
        self.purchase_history_tree.heading("quantity", text="数量")
        self.purchase_history_tree.heading("price", text="单价")
        self.purchase_history_tree.heading("total", text="总价")
        self.purchase_history_tree.heading("date", text="日期")
        
        # 设置列宽
        self.purchase_history_tree.column("product", width=180)
        self.purchase_history_tree.column("quantity", width=60)
        self.purchase_history_tree.column("price", width=60)
        self.purchase_history_tree.column("total", width=60)
        self.purchase_history_tree.column("date", width=120)
        
        # 添加滚动条
        purchase_scrollbar = ttk.Scrollbar(
            purchase_tree_frame, 
            orient=tk.VERTICAL, 
            command=self.purchase_history_tree.yview
        )
        self.purchase_history_tree.configure(yscrollcommand=purchase_scrollbar.set)
        
        # 打包组件
        self.purchase_history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        purchase_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # === 左面板：商品展示区域 ===
        # 创建商品框架在左面板
        self.products_frame = ttk.LabelFrame(left_panel, text="可用产品", padding="15")
        self.products_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 标题和刷新按钮行
        header_frame = ttk.Frame(self.products_frame)
        header_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 标题
        title_label = ttk.Label(
            header_frame, 
            text="产品列表", 
            style="Title.TLabel"
        )
        title_label.pack(side=tk.LEFT, padx=5, pady=5)
        
        # 添加刷新按钮
        refresh_btn = ModernButton(
            header_frame, 
            text="刷新产品", 
            command=lambda: self.mqtt_client.request_inventory(),
            style="primary"
        )
        refresh_btn.pack(side=tk.RIGHT, padx=5, pady=5)
        
        # 创建带滚动条的画布
        self.products_canvas = tk.Canvas(self.products_frame, bg=ModernUI.BG_COLOR, highlightthickness=0)
        self.products_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 添加滚动条
        self.products_scrollbar = ttk.Scrollbar(self.products_frame, orient=tk.VERTICAL, command=self.products_canvas.yview)
        self.products_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 配置画布
        self.products_canvas.configure(yscrollcommand=self.products_scrollbar.set)
        self.products_canvas.bind('<Configure>', lambda e: self.products_canvas.configure(scrollregion=self.products_canvas.bbox("all")))
        
        # 在画布内创建另一个框架
        self.products_container = ttk.Frame(self.products_canvas, style="TFrame")
        self.products_canvas.create_window((0, 0), window=self.products_container, anchor="nw")
        
        # 保持对产品图像的引用以防止垃圾回收
        self.product_images = []
    
    def show_login_popup(self):
        """显示登录弹窗对话框"""
        # 创建对话窗口
        login_dialog = tk.Toplevel(self.root)
        login_dialog.title("用户登录")
        login_dialog.geometry("400x180")
        login_dialog.transient(self.root)  # 使对话框成为主窗口的子窗口
        login_dialog.grab_set()  # 使对话框模态
        login_dialog.configure(bg=ModernUI.BG_COLOR)
        
        # 居中对话框
        login_dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + self.root.winfo_width()//2 - 200,
            self.root.winfo_rooty() + self.root.winfo_height()//2 - 90
        ))
        
        # 电话号码输入
        frame = ttk.Frame(login_dialog, padding="20", style="TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(
            frame, 
            text="用户登录", 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        title_label.pack(anchor=tk.CENTER, pady=(0, 15))
        
        # 电话输入框
        phone_frame = ttk.Frame(frame)
        phone_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(phone_frame, text="手机号码:", font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"])).pack(side=tk.LEFT, padx=(0, 10))
        phone_entry = ttk.Entry(phone_frame, width=25, font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"]))
        phone_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        phone_entry.focus_set()  # 设置焦点
        
        # 按钮框架
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=15)
        
        # 取消按钮
        cancel_btn = ModernButton(
            btn_frame, 
            text="取消", 
            command=lambda: login_dialog.destroy(),
            style="warning",
            width=12
        )
        cancel_btn.pack(side=tk.LEFT, padx=10)
        
        # 登录按钮
        login_btn = ModernButton(
            btn_frame, 
            text="登录", 
            command=lambda: self.process_login(phone_entry.get(), login_dialog),
            style="primary",
            width=12
        )
        login_btn.pack(side=tk.RIGHT, padx=10)
        
        # 绑定回车键到登录按钮
        login_dialog.bind('<Return>', lambda event: self.process_login(phone_entry.get(), login_dialog))
    
    def process_login(self, phone, dialog):
        """处理弹窗对话框中的登录"""
        if not phone.strip():
            messagebox.showerror("错误", "请输入手机号码", parent=dialog)
            return
            
        result = self.user_manager.verify_user(phone)
        if result['success']:
            self.current_user_label.config(text=f"欢迎回来: {result['username']}")
            # 使用浮窗提示替代弹窗
            show_toast(self.root, f"欢迎, {result['username']}!", message_type="success")
            
            # 切换层: 隐藏认证按钮，显示用户信息
            self.auth_buttons_frame.pack_forget()
            self.info_frame.pack(fill=tk.X, padx=10, pady=10)
            
            # 关闭对话框
            dialog.destroy()
            
            # 自动请求购买历史（但不显示）
            self.request_purchase_history()
        else:
            messagebox.showerror("错误", result['message'], parent=dialog)
    
    def login_user(self):
        """用于用户登录的旧方法 - 现在重定向到弹窗方法"""
        self.show_login_popup()
    
    def logout_user(self):
        """处理用户注销"""
        result = self.user_manager.logout_user()
        if result['success']:
            self.current_user_label.config(text="未登录")
            # 使用浮窗提示替代弹窗
            show_toast(self.root, "成功退出登录!", message_type="success")
            
            # 切换层: 隐藏所有用户相关框架，显示认证按钮
            self.info_frame.pack_forget()
            self.history_frame.pack_forget()  # 同时隐藏历史层（如果可见）
            self.auth_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
            
            # 清除已购买产品ID以移除推荐
            self.purchased_product_ids = set()
            
            # 刷新产品显示以移除高亮
            self.root.after(0, self.display_products)
        else:
            messagebox.showerror("错误", result['message'])
    
    def show_purchase_history(self):
        """切换到购买历史视图（第三层）"""
        # 切换层: 隐藏用户信息，显示购买历史
        self.info_frame.pack_forget()
        self.history_frame.pack(fill=tk.BOTH, expand=True)
        
        # 请求购买历史数据
        self.request_purchase_history()
    
    def back_to_user_info(self):
        """从购买历史返回到用户信息（第二层）"""
        # 切换层: 隐藏购买历史，显示用户信息
        self.history_frame.pack_forget()
        self.info_frame.pack(fill=tk.X, padx=10, pady=10)
    
    def show_register_popup(self):
        """显示注册弹窗对话框"""
        # 创建对话窗口
        register_dialog = tk.Toplevel(self.root)
        register_dialog.title("用户注册")
        register_dialog.geometry("400x250")
        register_dialog.transient(self.root)  # 使对话框成为主窗口的子窗口
        register_dialog.grab_set()  # 使对话框模态
        register_dialog.configure(bg=ModernUI.BG_COLOR)
        
        # 居中对话框
        register_dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + self.root.winfo_width()//2 - 200,
            self.root.winfo_rooty() + self.root.winfo_height()//2 - 125
        ))
        
        # 注册表单
        frame = ttk.Frame(register_dialog, padding="20", style="TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(
            frame, 
            text="新用户注册", 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        title_label.pack(anchor=tk.CENTER, pady=(0, 15))
        
        # 用户名输入
        username_frame = ttk.Frame(frame)
        username_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(username_frame, text="用户名:", font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"])).pack(side=tk.LEFT, padx=(0, 10))
        username_entry = ttk.Entry(username_frame, width=25, font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"]))
        username_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        username_entry.focus_set()  # 设置焦点
        
        # 电话号码输入
        phone_frame = ttk.Frame(frame)
        phone_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(phone_frame, text="手机号码:", font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"])).pack(side=tk.LEFT, padx=(0, 10))
        reg_phone_entry = ttk.Entry(phone_frame, width=25, font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"]))
        reg_phone_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 按钮框架
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=15)
        
        # 取消按钮
        cancel_btn = ModernButton(
            btn_frame, 
            text="取消", 
            command=lambda: register_dialog.destroy(),
            style="warning",
            width=12
        )
        cancel_btn.pack(side=tk.LEFT, padx=10)
        
        # 注册按钮
        register_btn = ModernButton(
            btn_frame, 
            text="注册", 
            command=lambda: self.process_registration(
                username_entry.get(), 
                reg_phone_entry.get(), 
                register_dialog),
            style="success",
            width=12
        )
        register_btn.pack(side=tk.RIGHT, padx=10)
        
        # 绑定回车键到注册按钮
        register_dialog.bind('<Return>', lambda event: self.process_registration(
            username_entry.get(), reg_phone_entry.get(), register_dialog))
    
    def process_registration(self, username, phone, dialog):
        """处理弹窗对话框中的注册"""
        if not username.strip() or not phone.strip():
            messagebox.showerror("错误", "请输入用户名和手机号码", parent=dialog)
            return
            
        result = self.user_manager.register_user(username, phone)
        if result['success']:
            # 使用浮窗提示替代弹窗
            show_toast(self.root, "用户注册成功!", message_type="success")
            
            # 关闭对话框
            dialog.destroy()
            
            # 注册后自动登录用户
            login_result = self.user_manager.verify_user(phone)
            if login_result['success']:
                self.current_user_label.config(text=f"欢迎, {login_result['username']}")
                
                # 切换层: 隐藏认证按钮，显示用户信息
                self.auth_buttons_frame.pack_forget()
                self.info_frame.pack(fill=tk.X, padx=10, pady=10)
                
                # 自动请求购买历史（但不显示）
                self.request_purchase_history()
        else:
            messagebox.showerror("错误", result['message'], parent=dialog)
    
    def register_user(self):
        """用于用户注册的旧方法 - 现在重定向到弹窗方法"""
        self.show_register_popup()
    
    def delete_user(self):
        """处理当前登录用户的删除"""
        # 获取当前用户
        current_user = self.user_manager.get_current_user()
        
        if not current_user:
            messagebox.showerror("错误", "当前没有用户登录")
            return
            
        phone = current_user.get('phone')
        username = current_user.get('username')
        
        if messagebox.askyesno("确认", f"您确定要删除您的账户 ({username}) 吗?"):
            result = self.user_manager.delete_user(phone)
            if result['success']:
                # 使用浮窗提示替代弹窗
                show_toast(self.root, "您的账户已成功删除!", message_type="success")
                
                # 更新UI - 用户已删除，所以注销他们
                self.current_user_label.config(text="未登录")
                
                # 切换层: 隐藏所有用户相关框架，显示认证按钮
                self.info_frame.pack_forget()
                self.history_frame.pack_forget()  # 同时隐藏历史层（如果可见）
                self.auth_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
                
                # 清除已购买产品ID以移除推荐
                self.purchased_product_ids = set()
                
                # 刷新产品显示以移除高亮
                self.root.after(0, self.display_products)
            else:
                messagebox.showerror("错误", result['message'])
    
    def on_closing(self):
        """处理窗口关闭事件"""
        if messagebox.askyesno("退出", "您想要退出吗?"):
            try:
                # 无论当前状态如何，都发送inactive状态
                logger.info("发送inactive状态并断开连接")
                # 临时激活状态报告以确保发送inactive状态
                self.mqtt_client.status_reporting_active = True
                self.mqtt_client.publish_status("inactive")
                # 断开MQTT连接
                self.mqtt_client.disconnect()
            except Exception as e:
                logger.error(f"关闭时错误: {str(e)}")
                
            # 关闭窗口
            self.root.destroy()
        # 如果用户取消，不执行任何操作
        
    def setup_periodic_status_reporting(self):
        """设置每5秒报告一次状态"""
        def report_status():
            # 检查是否应该继续报告状态
            if self.mqtt_client.status_reporting_active:
                # 获取当前状态
                current_status = self.mqtt_client.current_status
                # 发布状态
                self.mqtt_client.publish_status(current_status)
                logger.info(f"发送定期状态报告: {current_status}")
            else:
                logger.info("状态报告已暂停，当前状态为: " + self.mqtt_client.current_status)
                
            # 安排5秒后的下一次状态报告
            self.root.after(5000, report_status)
            
        # 开始第一个状态报告周期
        self.root.after(5000, report_status)
        logger.info("已启动定期状态报告（每5秒）")
        
    def handle_status_command(self, status):
        """处理来自Master的状态命令"""
        logger.info(f"收到状态命令: {status}")
        
        # 更新UI显示
        self.status_var.set(status)
        
        # 根据状态更改标签颜色
        if status == "active":
            self.status_label.configure(foreground=ModernUI.SECONDARY_COLOR)  # 绿色
        elif status == "inactive":
            self.status_label.configure(foreground=ModernUI.DARK)  # 灰色
        elif status == "maintenance":
            self.status_label.configure(foreground=ModernUI.WARNING_COLOR)  # 橙色
        elif status == "error":
            self.status_label.configure(foreground=ModernUI.ACCENT_COLOR)  # 红色
        
        # 使用浮窗提示替代弹窗
        show_toast(self.root, f"售货机状态已更改为: {status}", message_type="info")

    def load_products(self):
        """通过MQTT请求产品信息"""
        # 显示加载消息
        for widget in self.products_container.winfo_children():
            widget.destroy()
        
        loading_label = ttk.Label(
            self.products_container, 
            text="正在加载产品...", 
            font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
            foreground=ModernUI.PRIMARY_COLOR
        )
        loading_label.pack(pady=40)
        
        # 通过MQTT请求库存数据
        # 这将触发MQTT响应，调用handle_inventory_update
        success = self.mqtt_client.request_inventory()
        
        if not success:
            # 如果请求失败，显示错误消息
            for widget in self.products_container.winfo_children():
                widget.destroy()
            error_label = ttk.Label(
                self.products_container, 
                text="请求产品失败。请检查MQTT连接。",
                font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["medium"]),
                foreground=ModernUI.ACCENT_COLOR
            )
            error_label.pack(pady=40)
    
    def request_purchase_history(self):
        """请求当前用户的购买历史"""
        current_user = self.user_manager.get_current_user()
        if not current_user:
            messagebox.showerror("错误", "没有用户登录")
            return
        
        user_id = current_user.get('id')
        if not user_id:
            messagebox.showerror("错误", "无效的用户信息")
            return
        
        # 清除现有数据并显示加载消息
        self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
        
        # 加载指示器
        loading_item = self.purchase_history_tree.insert("", "end", values=("正在加载购买历史...", "", "", "", ""))
        
        # 通过MQTT请求购买历史
        success = self.mqtt_client.request_user_purchase_history(user_id)
        
        if not success:
            self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
            self.purchase_history_tree.insert("", "end", values=("请求购买历史失败", "", "", "", ""))
    
    def handle_purchase_history_update(self, user_id, purchase_history):
        """处理从MQTT接收的购买历史数据"""
        try:
            # 清除现有数据
            self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
            
            current_user = self.user_manager.get_current_user()
            if not current_user or str(current_user.get('id')) != str(user_id):
                # 历史不是当前用户的，忽略它
                return
            
            if not purchase_history:
                # 没有购买历史
                self.purchase_history_tree.insert("", "end", values=("没有找到购买历史", "", "", "", ""))
                # 清除已购买产品ID
                self.purchased_product_ids = set()
                return
            
            # 清除并更新已购买产品ID以供推荐
            self.purchased_product_ids = set()
            for purchase in purchase_history:
                if 'product_id' in purchase:
                    self.purchased_product_ids.add(purchase['product_id'])
            
            logger.info(f"用户之前已购买 {len(self.purchased_product_ids)} 种唯一产品")
            
            # 刷新产品显示以高亮已购买产品
            self.root.after(0, self.display_products)
            
            # 用购买历史数据填充树状视图
            for purchase in purchase_history:
                # 格式化日期（从ISO格式到更可读的格式）
                try:
                    timestamp = purchase.get('timestamp', '')
                    date_parts = timestamp.split('T')
                    date = date_parts[0]
                    time = date_parts[1].split('.')[0] if '.' in date_parts[1] else date_parts[1]
                    formatted_date = f"{date} {time}"
                except:
                    formatted_date = purchase.get('timestamp', '')
                
                # 插入到树状视图
                self.purchase_history_tree.insert(
                    "", "end", 
                    values=(
                        purchase.get('product_name', ''),
                        purchase.get('quantity', ''),
                        f"¥{purchase.get('price', 0):.2f}",
                        f"¥{purchase.get('total_amount', 0):.2f}",
                        formatted_date
                    )
                )
            
            # 不需要在这里使框架可见，因为它由show_purchase_history处理
            
        except Exception as e:
            logger.error(f"处理购买历史时出错: {e}", exc_info=True)
            self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
            self.purchase_history_tree.insert("", "end", values=(f"错误: {str(e)}", "", "", "", ""))
    
    def handle_inventory_update(self, inventory_data):
        """处理来自MQTT的库存更新"""
        logger.info(f"收到库存更新，包含 {len(inventory_data)} 个产品")
        
        # 记录一些产品的详细信息
        for i, product in enumerate(inventory_data[:3]):  # 记录前3个产品
            logger.info(f"产品 {i+1}: ID={product.get('product_id')}, 名称={product.get('product_name')}, 数量={product.get('quantity')}")
        
        if len(inventory_data) > 3:
            logger.info(f"... 还有 {len(inventory_data) - 3} 个更多的产品")
        
        # 存储产品数据
        self.products = inventory_data
        
        # 用产品数据更新UI
        self.root.after(0, self.display_products)
    
    def display_products(self):
        """在UI中显示产品"""
        logger.info("在UI中更新产品显示")
        
        # 清除现有产品
        for widget in self.products_container.winfo_children():
            widget.destroy()
        
        # 重置产品图像列表
        self.product_images = []
        
        if not self.products:
            logger.warning("没有可显示的产品数据")
            no_products_label = ttk.Label(
                self.products_container, 
                text="没有可用产品", 
                font=(ModernUI.FONT_FAMILY, ModernUI.FONT_SIZES["large"], "bold"),
                foreground=ModernUI.PRIMARY_COLOR
            )
            no_products_label.pack(pady=40)
            return
        
        logger.info(f"在UI中显示 {len(self.products)} 个产品")
        
        # 在左侧面板中使用3列布局
        num_cols = 3
        current_row = 0
        current_col = 0
        
        # 为每个产品创建产品卡片
        for product in self.products:
            product_id = product.get("product_id")
            
            # 检查此产品之前是否被用户购买过
            is_purchased_before = product_id in self.purchased_product_ids
            
            # 创建产品卡片
            product_card = ProductCard(
                self.products_container,
                product,
                is_recommended=is_purchased_before,
                purchase_command=lambda p=product: self.purchase_product(p)
            )
            
            product_card.grid(row=current_row, column=current_col, padx=10, pady=10, sticky="nsew")
            
            # 在单独线程中获取并更新产品图像
            threading.Thread(
                target=self.load_product_image,
                args=(product["product_id"], product_card),
                daemon=True
            ).start()
            
            # 更新网格位置
            current_col += 1
            if current_col >= num_cols:
                current_col = 0
                current_row += 1
                
        # 配置网格列以具有相等的宽度
        for i in range(num_cols):
            self.products_container.columnconfigure(i, weight=1)

    def create_placeholder_image(self, width, height):
        """为产品创建占位图像"""
        placeholder = Image.new('RGB', (width, height), color='#f0f0f0')
        return ImageTk.PhotoImage(placeholder)
    
    def load_product_image(self, product_id, product_card):
        """异步加载产品图像"""
        try:
            logger.info(f"正在加载产品ID的图像: {product_id}")
            result = self.api_client.get_product_image(product_id)
            
            if result["success"]:
                # 从二进制数据打开图像
                image_data = result["image_data"]
                img = Image.open(io.BytesIO(image_data))
                
                # 保持原始比例缩放图片以适应140x140的框，不拉伸
                width, height = img.size
                max_size = 140
                
                # 计算缩放比例，保持原始比例
                if width > height:
                    new_width = max_size
                    new_height = int(height * (max_size / width))
                else:
                    new_height = max_size
                    new_width = int(width * (max_size / height))
                
                # 使用高质量的缩放算法LANCZOS
                img = img.resize((new_width, new_height), Image.LANCZOS)
                
                # 创建一个新的白色背景图像
                bg_img = Image.new('RGB', (max_size, max_size), color='white')
                
                # 计算粘贴位置（使图像居中）
                paste_x = (max_size - new_width) // 2
                paste_y = (max_size - new_height) // 2
                
                # 将缩放后的图像粘贴到背景图像上
                bg_img.paste(img, (paste_x, paste_y))
                
                # 转换为PhotoImage
                photo_img = ImageTk.PhotoImage(bg_img)
                
                # 在主线程中更新图像
                self.root.after(0, lambda: product_card.update_image(photo_img))
                logger.info(f"成功加载产品ID的图像: {product_id}")
            else:
                logger.warning(f"加载产品图像失败: {result.get('message', '未知错误')}")
        except Exception as e:
            logger.error(f"为ID {product_id} 加载产品图像失败: {e}")
    
    def purchase_product(self, product):
        """处理产品购买"""
        # 检查用户是否已登录
        current_user = self.user_manager.get_current_user()
        if not current_user:
            # 使用浮窗提示替代弹窗
            show_toast(self.root, "请登录以购买产品", message_type="warning")
            return
        
        # 检查是否有可用数量
        if product['quantity'] <= 0:
            # 使用浮窗提示替代弹窗
            show_toast(self.root, "该产品当前缺货", message_type="warning")
            return
        
        # 显示确认对话框
        if messagebox.askyesno("确认购买", f"购买 {product['product_name']} 以 ¥{product['price']}?"):
            try:
                # 准备购买数据
                purchase_data = {
                    "user_id": current_user["id"],
                    "product_id": product["product_id"],
                    "quantity": 1
                }
                
                # 通过MQTT发布购买事件
                purchase_topic = f"vending/machine/{self.machine_id}/purchase"
                result = self.mqtt_client.client.publish(purchase_topic, json.dumps(purchase_data), qos=1)
                
                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    # 使用浮窗提示替代弹窗
                    show_toast(self.root, f"您已购买 {product['product_name']}", message_type="success")
                    
                    # 购买后请求更新的库存
                    self.mqtt_client.request_inventory()
                    
                    # 购买后自动刷新购买历史
                    self.request_purchase_history()
                else:
                    # 错误信息保留弹窗，因为这是需要用户注意的错误
                    messagebox.showerror("购买失败", "处理购买失败。请再试一次。")
            except Exception as e:
                logger.error(f"购买错误: {e}")
                messagebox.showerror("购买错误", f"发生错误: {str(e)}")

def main():
    try:
        # 记录系统信息
        logger.info(f"启动自动售货机客户端应用程序")
        logger.info(f"Python版本: {sys.version}")
        logger.info(f"当前工作目录: {os.getcwd()}")
        
        root = tk.Tk()
        app = VendingMachineApp(root)
        root.mainloop()
    except Exception as e:
        logger.error(f"应用程序错误: {e}", exc_info=True)
        messagebox.showerror("错误", f"应用程序错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
