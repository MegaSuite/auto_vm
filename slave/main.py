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
        self.root.geometry("800x600")
        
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
        
        # Setup on close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def create_user_interface(self):
        """Create the user interface"""
        main_frame = ttk.Frame(self.main_frame)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Machine info frame
        machine_frame = ttk.LabelFrame(main_frame, text="Machine Information", padding="10")
        machine_frame.pack(fill=tk.X, padx=10, pady=10)
        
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
        
        # User login frame
        login_frame = ttk.LabelFrame(main_frame, text="User Login", padding="10")
        login_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Phone number entry
        ttk.Label(login_frame, text="Phone Number:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.phone_entry = ttk.Entry(login_frame, width=30)
        self.phone_entry.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Login button
        login_btn = ttk.Button(login_frame, text="Login", command=self.login_user)
        login_btn.grid(row=0, column=2, padx=10, pady=5)
        
        # User registration frame
        reg_frame = ttk.LabelFrame(main_frame, text="User Registration", padding="10")
        reg_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Username entry
        ttk.Label(reg_frame, text="Username:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.username_entry = ttk.Entry(reg_frame, width=30)
        self.username_entry.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Phone number entry for registration
        ttk.Label(reg_frame, text="Phone Number:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.reg_phone_entry = ttk.Entry(reg_frame, width=30)
        self.reg_phone_entry.grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # Register button
        register_btn = ttk.Button(reg_frame, text="Register", command=self.register_user)
        register_btn.grid(row=1, column=2, padx=10, pady=5)
        
        # User deletion frame
        del_frame = ttk.LabelFrame(main_frame, text="Delete User", padding="10")
        del_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Phone number entry for deletion
        ttk.Label(del_frame, text="Phone Number:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.del_phone_entry = ttk.Entry(del_frame, width=30)
        self.del_phone_entry.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Delete button
        delete_btn = ttk.Button(del_frame, text="Delete", command=self.delete_user)
        delete_btn.grid(row=0, column=2, padx=10, pady=5)
        
        # User info display
        info_frame = ttk.LabelFrame(main_frame, text="Current User", padding="10")
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.current_user_label = ttk.Label(info_frame, text="Not logged in")
        self.current_user_label.pack(pady=10)
        
        # Create logout button frame (initially hidden)
        self.logout_frame = ttk.Frame(info_frame)
        self.logout_btn = ttk.Button(self.logout_frame, text="Logout", command=self.logout_user)
        self.logout_btn.pack(pady=5)
        # The logout frame will be shown after successful login
        
        # Create purchase history button
        self.purchase_history_btn = ttk.Button(self.logout_frame, text="View Purchase History", 
                                              command=self.request_purchase_history)
        self.purchase_history_btn.pack(pady=5)
        
        # Create purchase history frame (initially hidden)
        self.purchase_history_frame = ttk.LabelFrame(main_frame, text="Purchase History", padding="10")
        
        # Add a treeview for purchase history
        self.purchase_history_tree = ttk.Treeview(self.purchase_history_frame, 
                                               columns=("product", "quantity", "price", "total", "date"),
                                               show="headings")
        
        # Define columns
        self.purchase_history_tree.heading("product", text="Product")
        self.purchase_history_tree.heading("quantity", text="Quantity")
        self.purchase_history_tree.heading("price", text="Price")
        self.purchase_history_tree.heading("total", text="Total")
        self.purchase_history_tree.heading("date", text="Date")
        
        # Set column widths
        self.purchase_history_tree.column("product", width=200)
        self.purchase_history_tree.column("quantity", width=70)
        self.purchase_history_tree.column("price", width=70)
        self.purchase_history_tree.column("total", width=70)
        self.purchase_history_tree.column("date", width=150)
        
        # Add scrollbar
        purchase_scrollbar = ttk.Scrollbar(self.purchase_history_frame, orient=tk.VERTICAL, 
                                         command=self.purchase_history_tree.yview)
        self.purchase_history_tree.configure(yscrollcommand=purchase_scrollbar.set)
        
        # Pack widgets
        self.purchase_history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        purchase_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Create Products Frame
        self.products_frame = ttk.LabelFrame(main_frame, text="Available Products", padding="10")
        self.products_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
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
    
    def login_user(self):
        """Handle user login"""
        phone = self.phone_entry.get().strip()
        if not phone:
            messagebox.showerror("Error", "Please enter a phone number")
            return
            
        result = self.user_manager.verify_user(phone)
        if result['success']:
            self.current_user_label.config(text=f"Logged in: {result['username']} ({phone})")
            messagebox.showinfo("Success", f"Welcome, {result['username']}!")
            # Show logout button after successful login
            self.logout_frame.pack(pady=5)
            
            # Hide purchase history frame if it was visible
            self.purchase_history_frame.pack_forget()
        else:
            messagebox.showerror("Error", result['message'])
    
    def logout_user(self):
        """Handle user logout"""
        result = self.user_manager.logout_user()
        if result['success']:
            self.current_user_label.config(text="Not logged in")
            messagebox.showinfo("Success", "Logged out successfully!")
            # Hide logout button
            self.logout_frame.pack_forget()
            # Clear phone entry field
            self.phone_entry.delete(0, tk.END)
            # Hide purchase history frame if it was visible
            self.purchase_history_frame.pack_forget()
        else:
            messagebox.showerror("Error", result['message'])
    
    def register_user(self):
        """Handle user registration"""
        username = self.username_entry.get().strip()
        phone = self.reg_phone_entry.get().strip()
        
        if not username or not phone:
            messagebox.showerror("Error", "Please enter both username and phone number")
            return
            
        result = self.user_manager.register_user(username, phone)
        if result['success']:
            self.username_entry.delete(0, tk.END)
            self.reg_phone_entry.delete(0, tk.END)
            messagebox.showinfo("Success", "User registered successfully!")
        else:
            messagebox.showerror("Error", result['message'])
    
    def delete_user(self):
        """Handle user deletion"""
        phone = self.del_phone_entry.get().strip()
        
        if not phone:
            messagebox.showerror("Error", "Please enter a phone number")
            return
            
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this user?"):
            # Check if the deleted user is the current user
            current_user = self.user_manager.get_current_user()
            current_user_phone = current_user.get('phone') if current_user else None
            
            result = self.user_manager.delete_user(phone)
            if result['success']:
                self.del_phone_entry.delete(0, tk.END)
                messagebox.showinfo("Success", "User deleted successfully!")
                
                # If the deleted user is the current user, update UI
                if phone == current_user_phone:
                    self.current_user_label.config(text="Not logged in")
                    # Hide logout button
                    self.logout_frame.pack_forget()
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
        
        # Show loading message in purchase history frame
        self.purchase_history_tree.delete(*self.purchase_history_tree.get_children())
        self.purchase_history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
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
                return
            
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
            
            # Make sure the frame is visible
            self.purchase_history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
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
        
        # Calculate number of columns (adjust as needed)
        num_cols = 3
        current_row = 0
        current_col = 0
        
        # Create a product card for each product
        for product in self.products:
            product_frame = ttk.Frame(self.products_container, borderwidth=1, relief="solid", padding=5)
            product_frame.grid(row=current_row, column=current_col, padx=10, pady=10, sticky="nsew")
            
            # Product Image
            image_frame = ttk.Frame(product_frame, width=120, height=120)
            image_frame.pack(pady=5)
            image_frame.pack_propagate(False)  # Prevent frame from shrinking
            
            # Add placeholder image initially
            placeholder_img = self.create_placeholder_image(120, 120)
            image_label = ttk.Label(image_frame, image=placeholder_img)
            image_label.pack(fill=tk.BOTH, expand=True)
            self.product_images.append(placeholder_img)  # Keep reference to prevent garbage collection
            
            # Product Name
            name_label = ttk.Label(product_frame, text=product["product_name"], font=("Arial", 12, "bold"))
            name_label.pack(pady=2)
            
            # Product Quantity
            quantity_label = ttk.Label(product_frame, text=f"Available: {product['quantity']}")
            quantity_label.pack(pady=2)
            
            # Product Price
            price_label = ttk.Label(product_frame, text=f"Price: ¥{product['price']:.2f}", font=("Arial", 10, "bold"))
            price_label.pack(pady=2)
            
            # Purchase button
            purchase_btn = ttk.Button(
                product_frame, 
                text="Purchase", 
                command=lambda p=product: self.purchase_product(p)
            )
            purchase_btn.pack(pady=5)
            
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
                
                # Resize image to fit in the frame (120x120)
                img = img.resize((120, 120), Image.LANCZOS)
                
                # Convert to PhotoImage
                photo_img = ImageTk.PhotoImage(img)
                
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
