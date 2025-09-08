import os
import sys
import logging
import configparser
from pathlib import Path

logger = logging.getLogger(__name__)

class ConfigManager:
    """
    Configuration manager for the vending machine slave node.
    Reads configuration from config.ini file.
    """
    
    def __init__(self):
        """Initialize the configuration manager"""
        self.config = configparser.ConfigParser()
        
        # Try to find config.ini in several locations
        # First, check current directory
        config_locations = [
            'config.ini',  # Current working directory
        ]
        
        # Find the first existing config file
        self.config_path = None
        for location in config_locations:
            if os.path.exists(location):
                self.config_path = location
                break
        
        if self.config_path is None:
            # Default to script directory if no config file found
            self.config_path = config_locations[0]
        print(f"Using configuration file: {self.config_path}")
        # Read configuration
        self.load_config()
    
    def load_config(self):
        """Load configuration from file"""
        try:
            logger.info(f"Loading configuration from {self.config_path}")
            if os.path.exists(self.config_path):
                # Explicitly use UTF-8 encoding to avoid codec issues
                with open(self.config_path, 'r', encoding='utf-8') as config_file:
                    self.config.read_file(config_file)
                logger.info("Configuration loaded successfully")
            else:
                logger.warning(f"Configuration file not found at {self.config_path}")
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
    
    def get_machine_id(self):
        """Get machine ID from configuration"""
        return self.config.get('Machine', 'machine_id', fallback='VM001')
    
    def get_machine_address(self):
        """Get machine address from configuration"""
        return self.config.get('Machine', 'address', fallback='Default Location')
    
    def get_mqtt_config(self):
        """Get MQTT configuration"""
        if 'MQTT' in self.config:
            return {
                'broker': self.config.get('MQTT', 'broker', fallback='localhost'),
                'port': self.config.getint('MQTT', 'port', fallback=9000),
                'username': self.config.get('MQTT', 'username', fallback='admin'),
                'password': self.config.get('MQTT', 'password', fallback='admin'),
                'client_id': self.config.get('MQTT', 'client_id', fallback='vending_slave')
            }
        else:
            return {
                'broker': 'localhost',
                'port': 9000,
                'username': 'admin',
                'password': 'admin',
                'client_id': 'vending_slave'
            }
    
    def get_master_api_url(self):
        """Get master API URL from configuration"""
        return self.config.get('Master', 'api_url', fallback='http://localhost:8000/api')
