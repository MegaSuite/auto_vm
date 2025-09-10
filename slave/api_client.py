import logging
import requests
import io
import base64
from PIL import Image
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

    def get_products(self, machine_id=None):
        """Get products available for a specific machine
        
        If machine_id is provided, returns products available in that machine.
        Otherwise returns all products.
        """
        try:
            # First, get all products
            response = requests.get(f"{self.api_url}/products/", timeout=5)
            
            if response.status_code != 200:
                logger.error(f"Failed to get products: {response.status_code} - {response.text}")
                return {"success": False, "message": f"API error: {response.status_code}"}
            
            # Parse the HTML to extract product data
            # This is a simplified approach - in production, you would want a proper API endpoint
            import re
            html_content = response.text
            
            # Extract product data using regex pattern matching
            product_pattern = r'<tr>\s*<td>(\d+)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>¥([\d.]+)</td>'
            products = []
            
            for match in re.finditer(product_pattern, html_content, re.DOTALL):
                product_id, name, category, price = match.groups()
                
                # Clean up extracted data
                name = name.strip()
                category = category.strip()
                price = float(price.strip())
                
                products.append({
                    "id": int(product_id),
                    "name": name,
                    "category": category,
                    "price": price,
                })
            
            return {
                "success": True,
                "products": products
            }
        except Exception as e:
            logger.error(f"Failed to get products: {str(e)}")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def get_product_image(self, product_id):
        """Get the image for a product"""
        try:
            image_url = f"{self.api_url}/products/{product_id}/image/"
            logger.info(f"Fetching product image from: {image_url}")
            
            response = requests.get(image_url, timeout=5)
            
            if response.status_code == 200:
                # Get content length for logging
                content_length = len(response.content)
                logger.info(f"Successfully fetched product image: {content_length} bytes")
                
                # Convert the binary image data to a PIL Image
                image_data = response.content
                return {"success": True, "image_data": image_data}
            else:
                logger.error(f"Failed to get product image: HTTP {response.status_code}")
                logger.debug(f"Response content: {response.text[:100]}...")  # First 100 chars
                return {
                    "success": False, 
                    "message": f"API error: HTTP {response.status_code}",
                    "status_code": response.status_code
                }
        except requests.RequestException as e:
            logger.error(f"Network error fetching product image: {str(e)}")
            return {"success": False, "message": f"Network error: {str(e)}"}
        except Exception as e:
            logger.error(f"Failed to get product image: {str(e)}")
            return {"success": False, "message": f"Error: {str(e)}"}
