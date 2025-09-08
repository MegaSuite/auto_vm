import sys
import os
import logging
import tkinter as tk
from tkinter import ttk, messagebox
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
        
        # Connect to MQTT broker
        self.mqtt_client.connect()
        
        # Set window title with machine ID
        self.root.title(f"Vending Machine - {self.machine_id}")
        
        # Send initial status
        self.mqtt_client.publish_status("active")
        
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
