import json
import logging
from typing import Dict, Any, Optional, List
import requests
from rich.console import Console

console = Console()
logger = logging.getLogger(__name__)


class MCPClient:
    """Client for interacting with MCP (Model Context Protocol) server."""
    
    def __init__(self, host: str = "localhost", port: int = 8080):
        self.base_url = f"http://{host}:{port}"
        self.session = requests.Session()
        
    def set_context(self, key: str, value: Any) -> bool:
        """
        Set a context value in the MCP server.
        
        Args:
            key: Context key
            value: Context value (will be JSON serialized)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            response = self.session.post(
                f"{self.base_url}/context/set",
                json={
                    "key": key,
                    "value": value
                },
                timeout=10
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to set context '{key}': {e}")
            return False
    
    def get_context(self, key: str) -> Optional[Any]:
        """
        Get a context value from the MCP server.
        
        Args:
            key: Context key
            
        Returns:
            Context value if found, None otherwise
        """
        try:
            response = self.session.get(
                f"{self.base_url}/context/get/{key}",
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("value")
        except Exception as e:
            logger.error(f"Failed to get context '{key}': {e}")
            return None
    
    def list_context_keys(self) -> List[str]:
        """
        List all available context keys.
        
        Returns:
            List of context keys
        """
        try:
            response = self.session.get(
                f"{self.base_url}/context/keys",
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("keys", [])
        except Exception as e:
            logger.error(f"Failed to list context keys: {e}")
            return []
    
    def delete_context(self, key: str) -> bool:
        """
        Delete a context key from the MCP server.
        
        Args:
            key: Context key to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            response = self.session.delete(
                f"{self.base_url}/context/delete/{key}",
                timeout=10
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to delete context '{key}': {e}")
            return False
    
    def clear_context(self) -> bool:
        """
        Clear all context from the MCP server.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            response = self.session.delete(
                f"{self.base_url}/context/clear",
                timeout=10
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to clear context: {e}")
            return False
    
    def get_deployment_state(self) -> Dict[str, Any]:
        """
        Get the current deployment state from MCP context.
        
        Returns:
            Deployment state dictionary
        """
        state = {}
        
        # Get all context keys
        keys = self.list_context_keys()
        
        # Get values for deployment-related keys
        deployment_keys = [
            "infrastructure_requirements",
            "selected_image",
            "network_config",
            "vm_placement",
            "deployment_status"
        ]
        
        for key in deployment_keys:
            if key in keys:
                value = self.get_context(key)
                if value is not None:
                    state[key] = value
        
        return state
    
    def update_deployment_status(self, status: str, details: Dict[str, Any]) -> bool:
        """
        Update deployment status in MCP context.
        
        Args:
            status: Deployment status (e.g., "in_progress", "completed", "failed")
            details: Additional status details
            
        Returns:
            True if successful, False otherwise
        """
        status_data = {
            "status": status,
            "timestamp": self._get_timestamp(),
            "details": details
        }
        
        return self.set_context("deployment_status", status_data)
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        import datetime
        return datetime.datetime.now().isoformat()