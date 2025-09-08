import logging
import requests
from requests.exceptions import RequestException

logger = logging.getLogger(__name__)

class APIClient:
    """
    API client for the vending machine slave node.
    Handles communication with the master node's API.
    """
    
    def __init__(self, api_url):
        """Initialize the API client"""
        self.api_url = api_url.rstrip('/')
        logger.info(f"API client initialized with URL: {self.api_url}")
    
    def get_user_by_phone(self, phone):
        """Get user by phone number
        
        Uses the search endpoint to find a user by phone number
        """
        try:
            response = requests.get(
                f"{self.api_url}/api/user/search/", 
                params={"phone": phone},
                timeout=5
            )
            
            if response.status_code == 200:
                user = response.json()
                return {"success": True, "user": user}
            elif response.status_code == 404:
                return {"success": False, "message": "User not found"}
            else:
                logger.error(f"API error: {response.status_code} - {response.text}")
                return {"success": False, "message": f"API error: {response.status_code}"}
        except RequestException as e:
            logger.error(f"API request failed: {e}")
            return {"success": False, "message": f"Connection error: {str(e)}"}
    
    def register_user(self, username, phone):
        """Register a new user"""
        try:
            data = {
                "username": username,
                "phone": phone
            }
            
            response = requests.post(f"{self.api_url}/api/user/register/", 
                                    json=data, 
                                    timeout=5)
            print(response.status_code, response.text)
            if response.status_code == 201:  # Created
                return {"success": True, "user": response.json()}
            else:
                error_msg = response.json() if response.status_code != 500 else "Server error"
                logger.error(f"User registration failed: {response.status_code} - {error_msg}")
                return {"success": False, "message": f"Registration failed: {error_msg}"}
        except RequestException as e:
            logger.error(f"API request failed: {e}")
            return {"success": False, "message": f"Connection error: {str(e)}"}
    
    def delete_user(self, user_id):
        """Delete user by ID"""
        try:
            response = requests.put(f"{self.api_url}/api/user/delete/{user_id}/",
                                  timeout=5)
            
            if response.status_code == 204:  # No Content
                return {"success": True}
            else:
                logger.error(f"User deletion failed: {response.status_code} - {response.text}")
                return {"success": False, "message": f"Deletion failed: {response.status_code}"}
        except RequestException as e:
            logger.error(f"API request failed: {e}")
            return {"success": False, "message": f"Connection error: {str(e)}"}
