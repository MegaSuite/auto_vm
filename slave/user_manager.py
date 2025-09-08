import logging
import re

logger = logging.getLogger(__name__)

class UserManager:
    """
    User manager for the vending machine slave node.
    Handles user operations like verification, registration, and deletion.
    """
    
    def __init__(self, api_client):
        """Initialize the user manager"""
        self.api_client = api_client
        self.current_user = None
        logger.info("User manager initialized")
    
    def verify_user(self, phone):
        """Verify user by phone number"""
        # Validate phone number format
        if not self._validate_phone(phone):
            return {"success": False, "message": "Invalid phone number format. Must be 11 digits."}
        
        # Get user from API
        result = self.api_client.get_user_by_phone(phone)
        
        if result["success"]:
            user = result["user"]
            # Check if user is deleted
            if user.get("is_deleted", False):
                return {"success": False, "message": "This user account has been deleted."}
                
            # Set current user
            self.current_user = user
            logger.info(f"User verified: {user['username']} (ID: {user['id']})")
            
            return {
                "success": True, 
                "user_id": user["id"],
                "username": user["username"],
                "phone": user["phone"]
            }
        else:
            logger.warning(f"User verification failed: {result['message']}")
            return result
    
    def register_user(self, username, phone):
        """Register a new user"""
        # Validate username
        if not self._validate_username(username):
            return {"success": False, "message": "Invalid username. Must be 3-100 characters."}
        
        # Validate phone number
        if not self._validate_phone(phone):
            return {"success": False, "message": "Invalid phone number format. Must be 11 digits."}
        
        # Register new user - the master API already handles duplicate phone numbers
        result = self.api_client.register_user(username, phone)
        
        if result["success"]:
            logger.info(f"User registered: {username} (Phone: {phone})")
            return {"success": True, "user": result["user"]}
        else:
            logger.warning(f"User registration failed: {result['message']}")
            return result
    
    def delete_user(self, phone):
        """Delete user by phone number"""
        # Validate phone number
        if not self._validate_phone(phone):
            return {"success": False, "message": "Invalid phone number format. Must be 11 digits."}
        
        # Get user by phone
        user_result = self.api_client.get_user_by_phone(phone)
        
        if not user_result["success"]:
            return user_result
            
        user = user_result["user"]
        user_id = user["id"]
        
        # Delete user
        result = self.api_client.delete_user(user_id)
        
        if result["success"]:
            logger.info(f"User deleted: ID {user_id} (Phone: {phone})")
            
            # Clear current user if it's the deleted user
            if self.current_user and self.current_user["id"] == user_id:
                self.current_user = None
                
            return {"success": True}
        else:
            logger.warning(f"User deletion failed: {result['message']}")
            return result
    
    def get_current_user(self):
        """Get current logged in user"""
        return self.current_user
    
    def logout_user(self):
        """Logout current user"""
        if self.current_user:
            logger.info(f"User logged out: {self.current_user['username']} (ID: {self.current_user['id']})")
            self.current_user = None
            return {"success": True, "message": "User logged out successfully"}
        return {"success": False, "message": "No user is currently logged in"}
    
    def _validate_username(self, username):
        """Validate username format"""
        return isinstance(username, str) and 3 <= len(username) <= 100
    
    def _validate_phone(self, phone):
        """Validate phone number format"""
        # Phone number must be 11 digits (China format)
        pattern = r'^\d{11}$'
        return bool(re.match(pattern, phone))
