import tkinter as tk
import time
import threading


class ToastNotification:
    """
    轻量级浮窗提示组件，用于显示非阻塞式的提示信息
    """
    def __init__(self, parent, message, duration=3000, bg_color="#333333", fg_color="white", 
                 position="bottom", padding=10, font=("Helvetica", 10), corner_radius=10,
                 success_color="#27ae60", info_color="#3498db", warning_color="#f39c12", error_color="#e74c3c"):
        """
        初始化轻量级浮窗提示
        
        Args:
            parent: 父窗口
            message: 提示消息
            duration: 显示持续时间（毫秒）
            bg_color: 背景颜色
            fg_color: 文字颜色
            position: 位置 ('top', 'bottom', 'center')
            padding: 内边距
            font: 字体
            corner_radius: 圆角半径
            success_color: 成功消息背景色
            info_color: 信息消息背景色
            warning_color: 警告消息背景色
            error_color: 错误消息背景色
        """
        self.parent = parent
        self.message = message
        self.duration = duration
        self.default_bg_color = bg_color
        self.fg_color = fg_color
        self.position = position
        self.padding = padding
        self.font = font
        self.corner_radius = corner_radius
        
        # 定义颜色类型
        self.colors = {
            "success": success_color,
            "info": info_color,
            "warning": warning_color,
            "error": error_color
        }
        
        self.bg_color = bg_color
        self.toast_window = None
        
    def show(self, message_type="info"):
        """
        显示浮窗提示
        
        Args:
            message_type: 消息类型 ('success', 'info', 'warning', 'error')
        """
        # 设置背景色
        if message_type in self.colors:
            self.bg_color = self.colors[message_type]
        else:
            self.bg_color = self.default_bg_color
            
        # 创建新窗口
        self.toast_window = tk.Toplevel(self.parent)
        self.toast_window.overrideredirect(True)  # 无边框窗口
        
        # 在Windows上设置透明度
        try:
            self.toast_window.attributes("-alpha", 0.9)  # 透明度
        except:
            pass  # 忽略不支持透明度的平台
            
        # 在macOS或Linux上设置为无装饰窗口
        try:
            self.toast_window.wm_attributes("-topmost", True)  # 保持在最前
        except:
            pass
            
        # 创建消息标签
        label = tk.Label(
            self.toast_window, 
            text=self.message,
            fg=self.fg_color,
            bg=self.bg_color,
            padx=self.padding * 2,
            pady=self.padding,
            font=self.font,
            wraplength=300  # 允许文本换行
        )
        label.pack()
        
        # 获取窗口大小
        self.toast_window.update_idletasks()
        window_width = self.toast_window.winfo_width()
        window_height = self.toast_window.winfo_height()
        
        # 获取父窗口位置和大小
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()
        
        # 计算位置
        if self.position == "top":
            x = parent_x + (parent_width // 2) - (window_width // 2)
            y = parent_y + 20
        elif self.position == "center":
            x = parent_x + (parent_width // 2) - (window_width // 2)
            y = parent_y + (parent_height // 2) - (window_height // 2)
        else:  # bottom
            x = parent_x + (parent_width // 2) - (window_width // 2)
            y = parent_y + parent_height - window_height - 40
            
        # 设置窗口位置
        self.toast_window.geometry(f"+{x}+{y}")
        
        # 圆角效果（需要覆盖现有边框）
        label.config(highlightthickness=0, bd=0)
        self.toast_window.config(bg=self.bg_color)
        self.toast_window.update_idletasks()
        
        # 创建线程自动关闭
        threading.Thread(target=self._auto_close, daemon=True).start()
        
    def _auto_close(self):
        """自动关闭浮窗的线程函数"""
        # 计算线性淡出效果的时间
        fade_duration = min(1000, self.duration / 3)  # 最多用1/3的时间来淡出，但不超过1秒
        fade_steps = 20  # 淡出步骤数
        fade_delay = fade_duration / fade_steps  # 每步延迟
        
        # 首先等待初始显示时间
        initial_display = self.duration - fade_duration
        if initial_display > 0:
            time.sleep(initial_display / 1000)
            
        # 如果窗口已被关闭，直接返回
        if not self.toast_window:
            return
            
        # 执行淡出效果
        current_alpha = 0.9
        alpha_step = current_alpha / fade_steps
        
        for _ in range(fade_steps):
            if not self.toast_window:
                return
                
            try:
                current_alpha -= alpha_step
                self.toast_window.attributes("-alpha", max(0.1, current_alpha))
                time.sleep(fade_delay / 1000)
            except:
                break  # 如果窗口已关闭或不支持alpha
                
        # 安全关闭窗口
        try:
            if self.toast_window:
                self.toast_window.destroy()
                self.toast_window = None
        except:
            pass


def show_toast(parent, message, message_type="info", duration=3000):
    """
    便捷函数: 显示浮窗提示
    
    Args:
        parent: 父窗口
        message: 提示消息
        message_type: 消息类型 ('success', 'info', 'warning', 'error')
        duration: 显示持续时间（毫秒）
    """
    toast = ToastNotification(parent, message, duration=duration)
    toast.show(message_type=message_type)