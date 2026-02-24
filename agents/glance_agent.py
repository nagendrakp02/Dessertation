import logging
from typing import Dict, Any, Optional, List
from rich.console import Console
from rich.panel import Panel

from .base_agent import BaseAgent
from core.mcp_client import MCPClient
from core.config import AppConfig

console = Console()
logger = logging.getLogger(__name__)


class GlanceAgent(BaseAgent):
    """Specialized agent for Glance (Image Service) operations."""
    
    def __init__(self, config: AppConfig, mcp_client: MCPClient):
        super().__init__("GlanceAgent", config, mcp_client)
        self.openstack = None
        
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Glance agent tasks.
        
        Args:
            context: Shared context from MCP
            
        Returns:
            Agent's result and updated context
        """
        try:
            # Initialize OpenStack connection
            self._init_openstack()
            
            # Get infrastructure requirements
            requirements = context.get("infrastructure_requirements", {})
            image_preference = requirements.get("image", "ubuntu")
            
            self.log_info(f"Searching for {image_preference} images...")
            
            # Find best matching image
            selected_image = await self._find_best_image(image_preference)
            
            if selected_image:
                self.log_success(f"Selected image: {selected_image['name']} (ID: {selected_image['id']})")
                
                # Update MCP context
                self.update_context("selected_image", selected_image)
                self.update_context("image_validation", {"status": "success", "image_id": selected_image["id"]})
                
                return {
                    "status": "success",
                    "image": selected_image,
                    "message": f"Successfully selected {selected_image['name']}"
                }
            else:
                self.log_error(f"No suitable {image_preference} image found")
                return {
                    "status": "failed",
                    "message": f"No suitable {image_preference} image found"
                }
                
        except Exception as e:
            self.log_error(f"Glance agent execution failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _init_openstack(self):
        """Initialize OpenStack connection."""
        import openstack
        
        self.openstack = openstack.connect(
            auth_url=self.config.openstack.auth_url,
            username=self.config.openstack.username,
            password=self.config.openstack.password,
            project_name=self.config.openstack.project_name,
            user_domain_id=self.config.openstack.user_domain_id,
            project_domain_id=self.config.openstack.project_domain_id,
            region_name=self.config.openstack.region_name,
            interface=self.config.openstack.interface,
            identity_api_version=self.config.openstack.identity_api_version
        )
    
    async def _find_best_image(self, image_preference: str) -> Optional[Dict[str, Any]]:
        """Find the best matching image based on preference."""
        try:
            # Get all available images
            images = list(self.openstack.image.images())
            
            if not images:
                self.log_error("No images available in OpenStack")
                return None
            
            # Filter images based on preference
            matching_images = []
            
            for image in images:
                image_name = image.name.lower()
                
                # Check if image matches preference
                if image_preference.lower() in image_name:
                    # Check if image is active and bootable
                    if (image.status == 'active' and 
                        image.disk_format == 'qcow2' and
                        image.container_format == 'bare'):
                        
                        matching_images.append({
                            'id': image.id,
                            'name': image.name,
                            'size': image.size,
                            'status': image.status,
                            'visibility': image.visibility,
                            'disk_format': image.disk_format,
                            'container_format': image.container_format
                        })
            
            if not matching_images:
                # If no exact match, try partial matching
                for image in images:
                    image_name = image.name.lower()
                    if any(keyword in image_name for keyword in ['ubuntu', 'centos', 'fedora', 'debian']):
                        if (image.status == 'active' and 
                            image.disk_format == 'qcow2' and
                            image.container_format == 'bare'):
                            
                            matching_images.append({
                                'id': image.id,
                                'name': image.name,
                                'size': image.size,
                                'status': image.status,
                                'visibility': image.visibility,
                                'disk_format': image.disk_format,
                                'container_format': image.container_format
                            })
            
            if matching_images:
                # Sort by size (prefer smaller images for faster deployment)
                matching_images.sort(key=lambda x: x['size'])
                return matching_images[0]
            else:
                return None
                
        except Exception as e:
            self.log_error(f"Failed to find images: {e}")
            return None
    
    def validate_image(self, image_id: str) -> bool:
        """
        Validate that an image is suitable for deployment.
        
        Args:
            image_id: Image ID to validate
            
        Returns:
            True if image is valid, False otherwise
        """
        try:
            image = self.openstack.image.get_image(image_id)
            
            # Check image status and properties
            if (image.status != 'active' or 
                image.disk_format != 'qcow2' or
                image.container_format != 'bare'):
                return False
            
            return True
            
        except Exception as e:
            self.log_error(f"Failed to validate image {image_id}: {e}")
            return False