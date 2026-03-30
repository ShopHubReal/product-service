"""
HTTP client for inter-service communication.
"""
import httpx
from typing import Optional, Dict, Any
from uuid import UUID
from config import config
import logging

logger = logging.getLogger(__name__)


class ServiceClient:
    """HTTP client for calling other microservices."""

    def __init__(self):
        self.timeout = httpx.Timeout(10.0, connect=5.0)

    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Validate JWT token with auth-service.

        Returns:
            User info if valid, None if invalid
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{config.AUTH_SERVICE_URL}/api/auth/validate",
                    json={"token": token}
                )

                if response.status_code == 200:
                    data = response.json()
                    if data.get("valid"):
                        return {
                            "user_id": data.get("user_id"),
                            "role": data.get("role")
                        }
                return None
        except Exception as e:
            logger.error(f"Failed to validate token with auth-service: {e}")
            return None

    async def get_stock_info(self, product_id: UUID, variant_id: Optional[UUID] = None) -> Optional[Dict[str, Any]]:
        """
        Get stock information from inventory-service.

        Returns:
            Stock info if available, None if not found or error
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                if variant_id:
                    url = f"{config.INVENTORY_SERVICE_URL}/api/inventory/stock/variant/{variant_id}"
                else:
                    url = f"{config.INVENTORY_SERVICE_URL}/api/inventory/stock/{product_id}"

                response = await client.get(url)

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    # No stock info available (might be new product)
                    return None
                else:
                    logger.warning(f"Unexpected status from inventory-service: {response.status_code}")
                    return None
        except Exception as e:
            logger.error(f"Failed to get stock info from inventory-service: {e}")
            return None

    async def index_product(self, product_data: Dict[str, Any]) -> bool:
        """
        Request search-service to index a product.

        Returns:
            True if successful, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{config.SEARCH_SERVICE_URL}/api/search/index",
                    json=product_data
                )

                if response.status_code in [200, 201]:
                    logger.info(f"Successfully indexed product: {product_data.get('product_id')}")
                    return True
                else:
                    logger.warning(f"Failed to index product: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Failed to index product with search-service: {e}")
            return False

    async def remove_from_index(self, product_id: UUID) -> bool:
        """
        Request search-service to remove a product from index.

        Returns:
            True if successful, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.delete(
                    f"{config.SEARCH_SERVICE_URL}/api/search/index/{product_id}"
                )

                if response.status_code in [200, 204]:
                    logger.info(f"Successfully removed product from index: {product_id}")
                    return True
                else:
                    logger.warning(f"Failed to remove product from index: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Failed to remove product from index: {e}")
            return False


# Global service client instance
service_client = ServiceClient()
