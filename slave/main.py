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

class VendingMachineApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vending Machine - Slave Node")
        self.root.geometry("1150x600")  # 修改为更宽的窗口尺寸
        
        # Create custom styles for recommended products
        style = ttk.Style()
        style.configure("Recommended.TFrame", background="#f0f8ff", borderwidth=2, relief="ridge")
        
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
        
        # Initialize user manager
        self.user_manager = UserManager(self.api_client)
        
        # Store purchased product IDs for recommendation
        self.purchased_product_ids = set()
        
        # Machine status
        self.machine_id = self.config_manager.get_machine_id()
        self.address = self.config_manager.get_machine_address()
        print(f"Machine ID: {self.machine_id}, Address: {self.address}")
        # Create main frame
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create the user interface
        self.create_user_interface()
        
        # Products data
        self.products = []
        
        # Connect to MQTT broker
        connection_success = self.mqtt_client.connect()
        logger.info(f"MQTT connection result: {connection_success}")
        
        # Set window title with machine ID
        self.root.title(f"Vending Machine - {self.machine_id}")
        
        # Send initial status
        self.mqtt_client.publish_status("active")
        
        # Request products via MQTT after a short delay to ensure connection is stable
        self.root.after(1500, self.load_products)
        
        # Setup periodic status reporting (every 5 seconds)
        self.setup_periodic_status_reporting()
        
        # Setup on close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def create_user_interface(self):
        """Create the user interface"""
        main_frame = ttk.Frame(self.main_frame)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左右两个主面板
        left_panel = ttk.Frame(main_frame)
        right_panel = ttk.Frame(main_frame)
        
        # 使用grid布局，左面板占60%，右面板占40%
        left_panel.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        main_frame.columnconfigure(0, weight=6)  # 左侧占比60%
        main_frame.columnconfigure(1, weight=4)  # 右侧占比40%
        main_frame.rowconfigure(0, weight=1)
        
        # === 右面板：机器信息与用户管理 ===
        # Machine info frame
        machine_frame = ttk.LabelFrame(right_panel, text="Machine Information", padding="10")
        machine_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Machine ID
        ttk.Label(machine_frame, text="Machine ID:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Label(machine_frame, text=self.machine_id).grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Machine Address
        ttk.Label(machine_frame, text="Location:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Label(machine_frame, text=self.address).grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # Status control
        ttk.Label(machine_frame, text="Machine Status:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.status_var = tk.StringVar()
        status_combo = ttk.Combobox(machine_frame, textvariable=self.status_var)
        status_combo['values'] = ('active', 'inactive', 'maintenance', 'error')
        status_combo.current(0)
        status_combo.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        # Update status button
        update_btn = ttk.Button(machine_frame, text="Update Status", 
                               command=lambda: self.mqtt_client.publish_status(self.status_var.get()))
        update_btn.grid(row=2, column=2, padx=10, pady=5)
        
        # Create a container frame for user authentication and user info
        self.user_container_frame = ttk.LabelFrame(right_panel, text="User Management", padding="10")
        self.user_container_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # ===== LAYER 1: Authentication Buttons =====
        # Create a frame for login and register buttons (first layer)
        self.auth_buttons_frame = ttk.Frame(self.user_container_frame)
        self.auth_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Login button
        login_btn = ttk.Button(self.auth_buttons_frame, text="User Login", 
                             command=self.show_login_popup, width=20)
        login_btn.pack(side=tk.LEFT, padx=10, pady=5)
        
        # Register button
        register_btn = ttk.Button(self.auth_buttons_frame, text="User Registration", 
                                command=self.show_register_popup, width=20)
        register_btn.pack(side=tk.RIGHT, padx=10, pady=5)
        
        # ===== LAYER 2: User Info Display =====
        # User info display (second layer, hidden initially)
        self.info_frame = ttk.Frame(self.user_container_frame)
        # Do not pack initially - will be shown after login/registration
        
        self.current_user_label = ttk.Label(self.info_frame, text="Not logged in")
        self.current_user_label.pack(pady=10)
        
        # Create button frame for user actions
        self.user_action_frame = ttk.Frame(self.info_frame)
        self.user_action_frame.pack(pady=5)
        
        # Add purchase history button
        self.history_btn = ttk.Button(self.user_action_frame, text="Purchase History", 
                                    command=self.show_purchase_history)
        self.history_btn.pack(fill=tk.X, padx=5, pady=5)
        
        # Create logout button frame
        self.logout_frame = ttk.Frame(self.info_frame)
        self.logout_frame.pack(pady=5)
        
        # Add logout button
        self.logout_btn = ttk.Button(self.logout_frame, text="Logout", command=self.logout_user)
        self.logout_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # Add delete button next to logout button
        self.delete_btn = ttk.Button(self.logout_frame, text="Delete Account", 
                                   command=self.delete_user, style="Accent.TButton")
        self.delete_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # ===== LAYER 3: Purchase History =====
        # Purchase history display (third layer, hidden initially)
        self.history_frame = ttk.Frame(self.user_container_frame)
        # Do not pack initially - will be shown when "Purchase History" is clicked
        
        # Add a header with a back button
        history_header_frame = ttk.Frame(self.history_frame)
        history_header_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Back button to return to user info
        back_btn = ttk.Button(history_header_frame, text="Back to User Info", 
                            command=self.back_to_user_info)
        back_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # Label for the history
        history_label = ttk.Label(history_header_frame, text="Your Purchase History", font=("Arial", 11, "bold"))
        history_label.pack(side=tk.LEFT, padx=20, pady=5)
        
        # Create purchase history frame with treeview
        purchase_tree_frame = ttk.Frame(self.history_frame)
        purchase_tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Add a treeview for purchase history
        self.purchase_history_tree = ttk.Treeview(purchase_tree_frame, 
                                               columns=("product", "quantity", "price", "total", "date"),
                                               show="headings")
        
        # Define columns
        self.purchase_history_tree.heading("product", text="Product")
        self.purchase_history_tree.heading("quantity", text="Quantity")
        self.purchase_history_tree.heading("price", text="Price")
        self.purchase_history_tree.heading("total", text="Total")
        self.purchase_history_tree.heading("date", text="Date")
        
        # Set column widths
        self.purchase_history_tree.column("product", width=180)
        self.purchase_history_tree.column("quantity", width=60)
        self.purchase_history_tree.column("price", width=60)
        self.purchase_history_tree.column("total", width=60)
        self.purchase_history_tree.column("date", width=120)
        
        # Add scrollbar
        purchase_scrollbar = ttk.Scrollbar(purchase_tree_frame, orient=tk.VERTICAL, 
                                         command=self.purchase_history_tree.yview)
        self.purchase_history_tree.configure(yscrollcommand=purchase_scrollbar.set)
        
        # Pack widgets
        self.purchase_history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        purchase_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # === 左面板：商品展示区域 ===
        # Create Products Frame in the left panel
        self.products_frame = ttk.LabelFrame(left_panel, text="Available Products", padding="10")
        self.products_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Add refresh button
        refresh_btn = ttk.Button(self.products_frame, text="Refresh Products", 
                                command=lambda: self.mqtt_client.request_inventory())
        refresh_btn.pack(anchor=tk.NE, padx=5, pady=5)
        
        # Create a canvas with scrollbar for products
        self.products_canvas = tk.Canvas(self.products_frame)
        self.products_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Add a scrollbar to the canvas
        self.products_scrollbar = ttk.Scrollbar(self.products_frame, orient=tk.VERTICAL, command=self.products_canvas.yview)
        self.products_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Configure the canvas
        self.products_canvas.configure(yscrollcommand=self.products_scrollbar.set)
        self.products_canvas.bind('<Configure>', lambda e: self.products_canvas.configure(scrollregion=self.products_canvas.bbox("all")))
        
        # Create another frame inside the canvas
        self.products_container = ttk.Frame(self.products_canvas)
        self.products_canvas.create_window((0, 0), window=self.products_container, anchor="nw")
        
        # Keep references to product images to prevent garbage collection
        self.product_images = []
    
    def show_login_popup(self):
        """Show the login popup dialog"""
        # Create a dialog window
        login_dialog = tk.Toplevel(self.root)
        login_dialog.title("User Login")
        login_dialog.geometry("400x150")
        login_dialog.transient(self.root)  # Make dialog a child of main window
        login_dialog.grab_set()  # Make dialog modal
        
        # Center the dialog on the main window
        login_dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + self.root.winfo_width()//2 - 200,
            self.root.winfo_rooty() + self.root.winfo_height()//2 - 75
        ))
        
        # Phone number entry
        frame = ttk.Frame(login_dialog, padding="20 20 20 20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Phone Number:").grid(row=0, column=0, sticky=tk.W, pady=10)
        phone_entry = ttk.Entry(frame, width=30)
        phone_entry.grid(row=0, column=1, sticky=tk.W, pady=10)
        phone_entry.focus_set()  # Set focus to entry
        
        # Button frame
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=1, column=0, columnspan=2, pady=10)
        
        # Cancel button
        cancel_btn = ttk.Button(btn_frame, text="Cancel", 
                             command=lambda: login_dialog.destroy())
        cancel_btn.pack(side=tk.LEFT, padx=10)
        
        # Login button
        login_btn = ttk.Button(btn_frame, text="Login", 
                             command=lambda: self.process_login(phone_entry.get(), login_dialog))
        login_btn.pack(side=tk.LEFT, padx=10)
        
        # Bind Enter key to login button
        login_dialog.bind('<Return>', lambda event: self.process_login(phone_entry.get(), login_dialog))
    
    def process_login(self, phone, dialog):
        """Process login from the popup dialog"""
        if not phone.strip():
            messagebox.showerror("Error", "Please enter a phone number", parent=dialog)
            return
            
        result = self.user_manager.verify_user(phone)
        if result['success']:
            self.current_user_label.config(text=f"Logged in: {result['username']} ({phone})")
            messagebox.showinfo("Success", f"Welcome, {result['username']}!")
            
            # Switch layers: Hide auth buttons, show user info
            self.auth_buttons_frame.pack_forget()
            self.info_frame.pack(fill=tk.X, padx=10, pady=10)
            
            # Close the dialog
            dialog.destroy()
            
            # Automatically request purchase history on login (but don't display yet)
            self.request_purchase_history()
        else:
            messagebox.showerror("Error", result['message'], parent=dialog)
    
    def login_user(self):
        """Legacy method for user login - now redirects to popup method"""
        self.show_login_popup()
    
    def logout_user(self):
        """Handle user logout"""
        result = self.user_manager.logout_user()
        if result['success']:
            self.current_user_label.config(text="Not logged in")
            messagebox.showinfo("Success", "Logged out successfully!")
            
            # Switch layers: Hide all user-related frames, show auth buttons
            self.info_frame.pack_forget()
            self.history_frame.pack_forget()  # Also hide history layer if visible
            self.auth_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
            
            # Clear purchased product IDs to remove recommendations
            self.purchased_product_ids = set()
            
            # Refresh product display to remove highlights
            self.root.after(0, self.display_products)
        else:
            messagebox.showerror("Error", result['message'])
    
    def show_purchase_history(self):
        """Switch to purchase history view (third layer)"""
        # Switch layers: Hide user info, show purchase history
        self.info_frame.pack_forget()
        self.history_frame.pack(fill=tk.BOTH, expand=True)
        
        # Request purchase history data
        self.request_purchase_history()
    
    def back_to_user_info(self):
        """Return from purchase history to user info (second layer)"""
        # Switch layers: Hide purchase history, show user info
        self.history_frame.pack_forget()
        self.info_frame.pack(fill=tk.X, padx=10, pady=10)
    
    def show_register_popup(self):
        """Show the registration popup dialog"""
        # Create a dialog window
        register_dialog = tk.Toplevel(self.root)
        register_dialog.title("User Registration")
        register_dialog.geometry("400x200")
        register_dialog.transient(self.root)  # Make dialog a child of main window
        register_dialog.grab_set()  # Make dialog modal
        
        # Center the dialog on the main window
        register_dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + self.root.winfo_width()//2 - 200,
            self.root.winfo_rooty() + self.root.winfo_height()//2 - 100
        ))
        
        # Registration form
        frame = ttk.Frame(register_dialog, padding="20 20 20 20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Username entry
        ttk.Label(frame, text="Username:").grid(row=0, column=0, sticky=tk.W, pady=10)
        username_entry = ttk.Entry(frame, width=30)
        username_entry.grid(row=0, column=1, sticky=tk.W, pady=10)
        username_entry.focus_set()  # Set focus to username entry
        
        # Phone number entry for registration
        ttk.Label(frame, text="Phone Number:").grid(row=1, column=0, sticky=tk.W, pady=10)
        reg_phone_entry = ttk.Entry(frame, width=30)
        reg_phone_entry.grid(row=1, column=1, sticky=tk.W, pady=10)
        
        # Button frame
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        # Cancel button
        cancel_btn = ttk.Button(btn_frame, text="Cancel", 
                             command=lambda: register_dialog.destroy())
        cancel_btn.pack(side=tk.LEFT, padx=10)
        
        # Register button
        register_btn = ttk.Button(btn_frame, text="Register", 
                                command=lambda: self.process_registration(
                                    username_entry.get(), 
                                    reg_phone_entry.get(), 
                                    register_dialog))
        register_btn.pack(side=tk.LEFT, padx=10)
        
        # Bind Enter key to register button
        register_dialog.bind('<Return>', lambda event: self.process_registration(
            username_entry.get(), reg_phone_entry.get(), register_dialog))
    
    def process_registration(self, username, phone, dialog):
        """Process registration from the popup dialog"""
        if not username.strip() or not phone.strip():
            messagebox.showerror("Error", "Please enter both username and phone number", parent=dialog)
            return
            
        result = self.user_manager.register_user(username, phone)
        if result['success']:
            messagebox.showinfo("Success", "User registered successfully!")
            
            # Close the dialog
            dialog.destroy()
            
            # Automatically log in the user after registration
            login_result = self.user_manager.verify_user(phone)
            if login_result['success']:
                self.current_user_label.config(text=f"Logged in: {login_result['username']} ({phone})")
                
                # Switch layers: Hide auth buttons, show user info
                self.auth_buttons_frame.pack_forget()
                self.info_frame.pack(fill=tk.X, padx=10, pady=10)
                
                # Automatically request purchase history (but don't display yet)
                self.request_purchase_history()
        else:
            messagebox.showerror("Error", result['message'], parent=dialog)
    
    def register_user(self):
        """Legacy method for user registration - now redirects to popup method"""
        self.show_register_popup()
    
    def delete_user(self):
        """Handle user deletion for the current logged-in user"""
        # Get current user
        current_user = self.user_manager.get_current_user()
        
        if not current_user:
            messagebox.showerror("Error", "No user is currently logged in")
            return
            
        phone = current_user.get('phone')
        username = current_user.get('username')
        
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete your account ({username})?"):
            result = self.user_manager.delete_user(phone)
            if result['success']:
                messagebox.showinfo("Success", "Your account has been deleted successfully!")
                
                # Update UI - user is deleted, so log them out
                self.current_user_label.config(text="Not logged in")
                
                # Switch layers: Hide all user-related frames, show auth buttons
                self.info_frame.pack_forget()
                self.history_frame.pack_forget()  # Also hide history layer if visible
                self.auth_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
                
                # Clear purchased product IDs to remove recommendations
                self.purchased_product_ids = set()
                
                # Refresh product display to remove highlights
                self.root.after(0, self.display_products)
            else:
                messagebox.showerror("Error", result['message'])
    
    def on_closing(self):
        """Handle window closing event"""
        if messagebox.askyesno("Quit", "Do you want to quit?"):
            # Send offline status
            self.mqtt_client.publish_status("inactive")
            # Disconnect MQTT
            self.mqtt_client.disconnect()
        # Close the window
        self.root.destroy()
        
    def setup_periodic_status_reporting(self):
        """Setup periodic status reporting every 5 seconds"""
        def report_status():
            # Get current status from the status combobox
            current_status = self.status_var.get()
            # Publish status
            self.mqtt_client.publish_status(current_status)
            # Schedule next status report after 5 seconds
            self.root.after(5000, report_status)
            
        # Start the first status report cycle
        self.root.after(5000, report_status)
        logger.info("Periodic status reporting started (every 5 seconds)")

    def load_products(self):
        """Request product information via MQTT"""
        # Show loading message
        for widget in self.products_container.winfo_children():
            widget.destroy()
        
        loading_label = ttk.Label(self.products_container, text="Loading products...", font=("Arial", 12))
        loading_label.pack(pady=20)
        
        # Request inventory data via MQTT
        # This will trigger the MQTT response which will call handle_inventory_update
        success = self.mqtt_client.request_inventory()
        
        if not success:
            # If request failed, show error message
            for widget in self.products_container.winfo_children():
                widget.destroy()
            error_label = ttk.Label(
                self.products_container, 
                text="Failed to request products. Check MQTT connection.",
                font=("Arial", 12)
            )
            error_label.pack(pady=20)
    
    def request_purchase_history(self):
        """Request the current user's purchase history"""
        current_user = self.user_manager.get_current_user()
        if not current_user:
            messagebox.showerror("Error", "No user is logged in")
            return
        
        user_id = current_user.get('id')
        if not user_id:
            messagebox.showerror("Error", "Invalid user information")
            return
        
        # Clear existing data and show loading message
        self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
        
        # Loading indicator
        loading_item = self.purchase_history_tree.insert("", "end", values=("Loading purchase history...", "", "", "", ""))
        
        # Request purchase history via MQTT
        success = self.mqtt_client.request_user_purchase_history(user_id)
        
        if not success:
            self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
            self.purchase_history_tree.insert("", "end", values=("Failed to request purchase history", "", "", "", ""))
    
    def handle_purchase_history_update(self, user_id, purchase_history):
        """Handle purchase history data received from MQTT"""
        try:
            # Clear existing data
            self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
            
            current_user = self.user_manager.get_current_user()
            if not current_user or str(current_user.get('id')) != str(user_id):
                # The history is not for the current user, ignore it
                return
            
            if not purchase_history:
                # No purchase history
                self.purchase_history_tree.insert("", "end", values=("No purchase history found", "", "", "", ""))
                # Clear purchased product IDs
                self.purchased_product_ids = set()
                return
            
            # Clear and update purchased product IDs for recommendations
            self.purchased_product_ids = set()
            for purchase in purchase_history:
                if 'product_id' in purchase:
                    self.purchased_product_ids.add(purchase['product_id'])
            
            logger.info(f"User has previously purchased {len(self.purchased_product_ids)} unique products")
            
            # Refresh product display to highlight purchased products
            self.root.after(0, self.display_products)
            
            # Populate treeview with purchase history data
            for purchase in purchase_history:
                # Format date (from ISO format to more readable format)
                try:
                    timestamp = purchase.get('timestamp', '')
                    date_parts = timestamp.split('T')
                    date = date_parts[0]
                    time = date_parts[1].split('.')[0] if '.' in date_parts[1] else date_parts[1]
                    formatted_date = f"{date} {time}"
                except:
                    formatted_date = purchase.get('timestamp', '')
                
                # Insert into treeview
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
            
            # No need to make the frame visible here as it's handled by show_purchase_history
            
        except Exception as e:
            logger.error(f"Error handling purchase history: {e}", exc_info=True)
            self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
            self.purchase_history_tree.insert("", "end", values=(f"Error: {str(e)}", "", "", "", ""))
    
    def handle_inventory_update(self, inventory_data):
        """Handle inventory update from MQTT"""
        logger.info(f"Received inventory update with {len(inventory_data)} products")
        
        # Log some details about the products
        for i, product in enumerate(inventory_data[:3]):  # Log first 3 products
            logger.info(f"Product {i+1}: ID={product.get('product_id')}, Name={product.get('product_name')}, Qty={product.get('quantity')}")
        
        if len(inventory_data) > 3:
            logger.info(f"... and {len(inventory_data) - 3} more products")
        
        # Store products data
        self.products = inventory_data
        
        # Update UI with product data
        self.root.after(0, self.display_products)
    
    def display_products(self):
        """Display products in the UI"""
        logger.info("Updating product display in UI")
        
        # Clear existing products
        for widget in self.products_container.winfo_children():
            widget.destroy()
        
        # Reset product images list
        self.product_images = []
        
        if not self.products:
            logger.warning("No products data available to display")
            ttk.Label(self.products_container, text="No products available", font=("Arial", 12)).pack(pady=20)
            return
        
        logger.info(f"Displaying {len(self.products)} products in UI")
        
        # 在左侧面板中使用3列布局，每个商品卡片为竖向排列
        num_cols = 3
        current_row = 0
        current_col = 0
        
        # Create a product card for each product
        for product in self.products:
            product_id = product.get("product_id")
            
            # Check if this product was purchased by the user before
            is_purchased_before = product_id in self.purchased_product_ids
            
            # Create frame with different style based on purchase history
            if is_purchased_before:
                # Create a highlighted frame for recommended products
                product_frame = ttk.Frame(self.products_container, style="Recommended.TFrame", padding=5)
                # Add a label to indicate it's a recommended product
                recommend_frame = ttk.Frame(product_frame)
                recommend_frame.pack(fill=tk.X, pady=2)
                recommend_label = ttk.Label(
                    recommend_frame, 
                    text="RECOMMENDED", 
                    font=("Arial", 8, "bold"),
                    foreground="#007bff"
                )
                recommend_label.pack(side=tk.LEFT)
            else:
                # Regular product frame
                product_frame = ttk.Frame(self.products_container, borderwidth=1, relief="solid", padding=5)
                
            product_frame.grid(row=current_row, column=current_col, padx=10, pady=10, sticky="nsew")
            
            # 创建竖向排列的产品卡片布局
            product_content = ttk.Frame(product_frame)
            product_content.pack(fill=tk.BOTH, expand=True)
            
            # 上方放图片
            image_frame = ttk.Frame(product_content, width=120, height=120)
            image_frame.pack(fill=tk.X, padx=5, pady=5)
            
            # Add placeholder image initially
            placeholder_img = self.create_placeholder_image(120, 120)
            image_label = ttk.Label(image_frame, image=placeholder_img)
            image_label.pack(fill=tk.BOTH, expand=True)
            self.product_images.append(placeholder_img)  # Keep reference to prevent garbage collection
            
            # 下方放信息
            info_frame = ttk.Frame(product_content)
            info_frame.pack(fill=tk.X, expand=True, padx=5)
            
            # Product Name
            name_label = ttk.Label(info_frame, text=product["product_name"], font=("Arial", 11, "bold"), wraplength=120)
            name_label.pack(anchor=tk.CENTER, pady=2)
            
            # Product Quantity
            quantity_label = ttk.Label(info_frame, text=f"Available: {product['quantity']}")
            quantity_label.pack(anchor=tk.CENTER, pady=2)
            
            # Product Price
            price_label = ttk.Label(info_frame, text=f"Price: ¥{product['price']:.2f}", font=("Arial", 10, "bold"))
            price_label.pack(anchor=tk.CENTER, pady=2)
            
            # Purchase button
            purchase_btn = ttk.Button(
                info_frame, 
                text="Purchase", 
                command=lambda p=product: self.purchase_product(p)
            )
            purchase_btn.pack(anchor=tk.CENTER, pady=5)
            
            # Fetch and update the product image in a separate thread
            threading.Thread(
                target=self.load_product_image,
                args=(product["product_id"], image_label),
                daemon=True
            ).start()
            
            # Update grid position
            current_col += 1
            if current_col >= num_cols:
                current_col = 0
                current_row += 1
                
        # Configure grid columns to have equal width
        for i in range(num_cols):
            self.products_container.columnconfigure(i, weight=1)

    def create_placeholder_image(self, width, height):
        """Create a placeholder image for products"""
        placeholder = Image.new('RGB', (width, height), color='#f0f0f0')
        return ImageTk.PhotoImage(placeholder)
    
    def load_product_image(self, product_id, image_label):
        """Load product image asynchronously"""
        try:
            logger.info(f"Loading image for product ID: {product_id}")
            result = self.api_client.get_product_image(product_id)
            
            if result["success"]:
                # Open image from binary data
                image_data = result["image_data"]
                img = Image.open(io.BytesIO(image_data))
                
                # 保持原始比例缩放图片以适应120x120的框，不拉伸
                width, height = img.size
                max_size = 120
                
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
                
                # Convert to PhotoImage
                photo_img = ImageTk.PhotoImage(bg_img)
                
                # Update image in the main thread
                self.root.after(0, lambda: self.update_product_image(image_label, photo_img))
                logger.info(f"Successfully loaded image for product ID: {product_id}")
            else:
                logger.warning(f"Failed to load product image: {result.get('message', 'Unknown error')}")
        except Exception as e:
            logger.error(f"Failed to load product image for ID {product_id}: {e}")
    
    def update_product_image(self, image_label, photo_img):
        """Update the product image in the UI (called from main thread)"""
        self.product_images.append(photo_img)  # Keep reference
        image_label.configure(image=photo_img)
    
    def purchase_product(self, product):
        """Handle product purchase"""
        # Check if user is logged in
        current_user = self.user_manager.get_current_user()
        if not current_user:
            messagebox.showwarning("Login Required", "Please log in to purchase products")
            return
        
        # Check if quantity is available
        if product['quantity'] <= 0:
            messagebox.showwarning("Out of Stock", "This product is currently out of stock")
            return
        
        # Show confirmation dialog
        if messagebox.askyesno("Confirm Purchase", f"Purchase {product['product_name']} for ¥{product['price']}?"):
            try:
                # Prepare purchase data
                purchase_data = {
                    "user_id": current_user["id"],
                    "product_id": product["product_id"],
                    "quantity": 1
                }
                
                # Publish purchase event via MQTT
                purchase_topic = f"vending/machine/{self.machine_id}/purchase"
                result = self.mqtt_client.client.publish(purchase_topic, json.dumps(purchase_data), qos=1)
                
                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    messagebox.showinfo("Purchase Successful", f"You have purchased {product['product_name']}")
                    
                    # Request updated inventory after purchase
                    self.mqtt_client.request_inventory()
                    
                    # Automatically refresh purchase history after purchase
                    self.request_purchase_history()
                else:
                    messagebox.showerror("Purchase Failed", "Failed to process purchase. Please try again.")
            except Exception as e:
                logger.error(f"Purchase error: {e}")
                messagebox.showerror("Purchase Error", f"An error occurred: {str(e)}")

def main():
    try:
        # Log system information
        logger.info(f"Starting Vending Machine Slave application")
        logger.info(f"Python version: {sys.version}")
        logger.info(f"Current working directory: {os.getcwd()}")
        
        root = tk.Tk()
        app = VendingMachineApp(root)
        root.mainloop()
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        messagebox.showerror("Error", f"Application error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
