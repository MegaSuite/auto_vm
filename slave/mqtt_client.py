import sys
import time
import json
import logging
import paho.mqtt.client as mqtt

logger = logging.getLogger(__name__)

class MQTTClient:
    """
    MQTT client for the vending machine slave node.
    Handles MQTT communication with the master node.
    """
    
    def __init__(self, mqtt_config, machine_id, api_client):
        """Initialize the MQTT client"""
        self.machine_id = machine_id
        self.api_client = api_client
        self.broker = mqtt_config['broker']
        self.port = mqtt_config['port']
        self.username = mqtt_config['username']
        self.password = mqtt_config['password']
        self.client_id = mqtt_config['client_id']
        
        # Create MQTT client
        self.client = mqtt.Client(client_id=f"{self.client_id}_{self.machine_id}")
        
        # Set username and password
        self.client.username_pw_set(self.username, self.password)
        
        # Set callbacks
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        
        # Connection status
        self.connected = False
        
        # Define topics
        self.status_topic = f"vending/machine/{self.machine_id}/status"
        self.inventory_update_topic = f"vending/machine/{self.machine_id}/inventory/update"
        self.inventory_request_topic = f"vending/machine/{self.machine_id}/inventory/request"
        self.purchase_event_topic = f"vending/machine/{self.machine_id}/purchase"
        
    def connect(self):
        """Connect to the MQTT broker"""
        try:
            logger.info(f"Connecting to MQTT broker {self.broker}:{self.port}")
            self.client.connect(self.broker, self.port, 60)
            
            # Start the loop
            self.client.loop_start()
            
            # Wait for connection
            timeout = 5
            start_time = time.time()
            while not self.connected and time.time() - start_time < timeout:
                time.sleep(0.1)
                
            if not self.connected:
                logger.warning("MQTT connection timeout")
                
            return self.connected
        except Exception as e:
            logger.error(f"MQTT connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the MQTT broker"""
        try:
            if self.connected:
                self.client.loop_stop()
                self.client.disconnect()
                logger.info("Disconnected from MQTT broker")
        except Exception as e:
            logger.error(f"MQTT disconnect error: {e}")
    
    def is_connected(self):
        """Check if connected to the MQTT broker"""
        return self.connected
    
    def on_connect(self, client, userdata, flags, rc):
        """Called when connected to the MQTT broker"""
        if rc == 0:
            logger.info("Connected to MQTT broker")
            self.connected = True
            
            # Subscribe to topics
            self.client.subscribe(f"vending/machine/{self.machine_id}/#")
            self.client.subscribe(f"vending/broadcast/#")
            
            # Publish initial status
            self.publish_status("active")
        else:
            logger.error(f"Failed to connect to MQTT broker, return code: {rc}")
            self.connected = False
    
    def on_disconnect(self, client, userdata, rc):
        """Called when disconnected from the MQTT broker"""
        logger.info(f"Disconnected from MQTT broker with code: {rc}")
        self.connected = False
        
        # Attempt to reconnect if not shutting down
        if rc != 0:
            logger.info("Attempting to reconnect...")
            try:
                self.client.reconnect()
            except Exception as e:
                logger.error(f"Reconnection failed: {e}")
    
    def on_message(self, client, userdata, msg):
        """Called when a message is received"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            logger.info(f"Received message: {topic} - {payload}")
            
            # Handle different message types
            if topic == self.inventory_request_topic:
                self.handle_inventory_request()
            elif topic.startswith("vending/broadcast"):
                self.handle_broadcast(topic, payload)
            
        except Exception as e:
            logger.error(f"Error handling message: {e}")
    
    def publish_status(self, status):
        """Publish machine status"""
        if not self.connected:
            logger.warning("Cannot publish status: Not connected to MQTT broker")
            return False
            
        try:
            payload = json.dumps({
                "machine_id": self.machine_id,
                "status": status,
                "timestamp": int(time.time())
            })
            
            result = self.client.publish(self.status_topic, payload, qos=1)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"Published status: {status}")
                return True
            else:
                logger.error(f"Failed to publish status: {result.rc}")
                return False
        except Exception as e:
            logger.error(f"Error publishing status: {e}")
            return False
    
    def handle_inventory_request(self):
        """Handle inventory request"""
        # This will be implemented in future iterations
        logger.info("Inventory request received - Not implemented yet")
    
    def handle_broadcast(self, topic, payload):
        """Handle broadcast messages"""
        try:
            data = json.loads(payload)
            message_type = topic.split('/')[-1]
            
            logger.info(f"Broadcast received: {message_type}")
            
            # Handle different broadcast types
            if message_type == "announcement":
                # Future: Display announcement
                pass
            elif message_type == "update":
                # Future: Handle update notification
                pass
        except json.JSONDecodeError:
            logger.error("Invalid JSON in broadcast message")
        except Exception as e:
            logger.error(f"Error handling broadcast: {e}")
