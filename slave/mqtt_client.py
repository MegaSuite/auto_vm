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
                logger.warning(f"MQTT connection timeout after {timeout} seconds")
                
            logger.info(f"MQTT connection status: {self.connected}")
            return self.connected
        except Exception as e:
            logger.error(f"MQTT connection error: {e}", exc_info=True)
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
            logger.info(f"Connected to MQTT broker {self.broker}:{self.port}")
            self.connected = True
            
            # Subscribe to topics
            logger.info(f"Subscribing to: vending/machine/{self.machine_id}/#")
            self.client.subscribe(f"vending/machine/{self.machine_id}/#")
            self.client.subscribe(f"vending/broadcast/#")
            
            # Subscribe specifically to inventory response topic
            inventory_response_topic = f"vending/machine/{self.machine_id}/inventory/response"
            logger.info(f"Subscribing specifically to: {inventory_response_topic}")
            self.client.subscribe(inventory_response_topic)
            
            # Publish initial status
            self.publish_status("active")
        else:
            rc_messages = {
                1: "Connection refused - incorrect protocol version",
                2: "Connection refused - invalid client identifier",
                3: "Connection refused - server unavailable",
                4: "Connection refused - bad username or password",
                5: "Connection refused - not authorised"
            }
            error_msg = rc_messages.get(rc, f"Unknown error code: {rc}")
            logger.error(f"Failed to connect to MQTT broker: {error_msg}")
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
            logger.info(f"Received MQTT message on topic: {topic}")
            logger.debug(f"Message payload: {payload}")
            
            # Log specific topics more verbosely
            if topic == f"vending/machine/{self.machine_id}/inventory/response":
                logger.info("Received inventory response message")
                self.handle_inventory_response(payload)
            elif topic == self.inventory_request_topic:
                logger.info("Received inventory request message")
                self.handle_inventory_request()
            elif topic.startswith("vending/broadcast"):
                logger.info(f"Received broadcast message on topic: {topic}")
                self.handle_broadcast(topic, payload)
            else:
                logger.info(f"Received unhandled message on topic: {topic}")
            
        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
    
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
        logger.info("Processing inventory request")
        # This could be implemented to respond with local inventory cache
        # For now, we just acknowledge it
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
            
    def request_inventory(self):
        """Request inventory data from the master"""
        if not self.connected:
            logger.warning("Cannot request inventory: Not connected to MQTT broker")
            return False
            
        try:
            logger.info(f"Requesting inventory for machine: {self.machine_id}")
            payload = json.dumps({
                "request": "inventory",
                "machine_id": self.machine_id,
                "timestamp": int(time.time())
            })
            
            result = self.client.publish(self.inventory_request_topic, payload, qos=1)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"Requested inventory for machine: {self.machine_id}")
                return True
            else:
                logger.error(f"Failed to request inventory: {result.rc}")
                return False
        except Exception as e:
            logger.error(f"Error requesting inventory: {e}")
            return False
    
    def handle_inventory_response(self, payload):
        """Handle inventory response from master"""
        try:
            # Parse inventory data
            inventory_data = json.loads(payload)
            logger.info(f"Received inventory data: {len(inventory_data)} products")
            
            # Notify subscribers (observers) about the inventory update
            if hasattr(self, 'inventory_callback') and callable(self.inventory_callback):
                self.inventory_callback(inventory_data)
            else:
                logger.warning("No inventory callback registered to handle inventory data")
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON in inventory response")
        except Exception as e:
            logger.error(f"Error handling inventory response: {e}")
    
    def set_inventory_callback(self, callback):
        """Set callback function to be called when inventory data is received"""
        self.inventory_callback = callback
