import logging
from typing import Dict, Any, Optional, List
from rich.console import Console
from rich.panel import Panel

from .base_agent import BaseAgent
from core.mcp_client import MCPClient
from core.config import AppConfig

console = Console()
logger = logging.getLogger(__name__)


class NovaAgent(BaseAgent):
    """Specialized agent for Nova (Compute) operations."""
    
    def __init__(self, config: AppConfig, mcp_client: MCPClient):
        super().__init__("NovaAgent", config, mcp_client)
        self.openstack = None
        
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Nova agent tasks.
        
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
            web_servers = requirements.get("web_servers", 1)
            database_servers = requirements.get("database_servers", 0)
            
            # Get selected image and network from context
            selected_image = self.get_context("selected_image")
            network_config = self.get_context("network_config")
            
            if not selected_image:
                self.log_error("No image selected for VM placement")
                return {
                    "status": "failed",
                    "message": "No image selected for VM placement"
                }
            
            if not network_config:
                self.log_error("No network configuration available")
                return {
                    "status": "failed",
                    "message": "No network configuration available"
                }
            
            self.log_info(f"Planning VM placement for {web_servers} web servers and {database_servers} database servers...")
            
            # Plan VM placement
            vm_placement = await self._plan_vm_placement(
                web_servers, 
                database_servers, 
                selected_image, 
                network_config
            )
            
            if vm_placement:
                self.log_success(f"VM placement planned successfully")
                
                # Update MCP context
                self.update_context("vm_placement", vm_placement)
                self.update_context("compute_validation", {"status": "success", "vm_count": len(vm_placement["vms"])})
                
                return {
                    "status": "success",
                    "vm_placement": vm_placement,
                    "message": "VM placement planned successfully"
                }
            else:
                self.log_error("Failed to plan VM placement")
                return {
                    "status": "failed",
                    "message": "Failed to plan VM placement"
                }
                
        except Exception as e:
            self.log_error(f"Nova agent execution failed: {e}")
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
    
    async def _plan_vm_placement(self, web_servers: int, database_servers: int, 
                                selected_image: Dict[str, Any], network_config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Plan VM placement strategy."""
        try:
            # Get available flavors
            flavors = self._get_available_flavors()
            
            # Get available availability zones
            availability_zones = self._get_availability_zones()
            
            # Get network details
            network_id = network_config["network"]["id"]
            subnet_id = network_config["subnet"]["id"]
            
            vms = []
            
            # Plan web servers
            for i in range(web_servers):
                flavor = self._select_flavor(flavors, "web")
                az = self._select_availability_zone(availability_zones, i)
                
                vm_config = {
                    "name": f"web-server-{i+1}",
                    "image_id": selected_image["id"],
                    "flavor_id": flavor["id"],
                    "network_id": network_id,
                    "subnet_id": subnet_id,
                    "availability_zone": az,
                    "role": "web",
                    "security_groups": [sg["id"] for sg in network_config["security_groups"]]
                }
                vms.append(vm_config)
            
            # Plan database servers
            for i in range(database_servers):
                flavor = self._select_flavor(flavors, "database")
                az = self._select_availability_zone(availability_zones, web_servers + i)
                
                vm_config = {
                    "name": f"database-server-{i+1}",
                    "image_id": selected_image["id"],
                    "flavor_id": flavor["id"],
                    "network_id": network_config["network"]["id"],
                    "subnet_id": subnet_config["subnet"]["id"],
                    "availability_zone": az,
                    "role": "database",
                    "security_groups": [sg["id"] for sg in network_config["security_groups"] if "database" in sg["name"].lower()]
                }
                vms.append(vm_config)
            
            placement_plan = {
                "vms": vms,
                "total_vms": len(vms),
                "web_servers": web_servers,
                "database_servers": database_servers,
                "selected_image": selected_image["name"],
                "network_id": network_id
            }
            
            self.log_info(f"Planned {len(vms)} VMs across {len(set(vm['availability_zone'] for vm in vms))} availability zones")
            return placement_plan
            
        except Exception as e:
            self.log_error(f"Failed to plan VM placement: {e}")
            return None
    
    def _get_available_flavors(self) -> List[Dict[str, Any]]:
        """Get available instance flavors."""
        try:
            flavors = list(self.openstack.compute.flavors())
            
            flavor_list = []
            for flavor in flavors:
                flavor_list.append({
                    "id": flavor.id,
                    "name": flavor.name,
                    "vcpus": flavor.vcpus,
                    "ram": flavor.ram,
                    "disk": flavor.disk,
                    "ephemeral": flavor.ephemeral,
                    "swap": flavor.swap,
                    "rxtx_factor": flavor.rxtx_factor
                })
            
            # Sort by vCPUs for easier selection
            flavor_list.sort(key=lambda x: x["vcpus"])
            return flavor_list
            
        except Exception as e:
            self.log_error(f"Failed to get available flavors: {e}")
            return []
    
    def _get_availability_zones(self) -> List[str]:
        """Get available availability zones."""
        try:
            zones = list(self.openstack.compute.availability_zones())
            return [zone.name for zone in zones if zone.state["available"]]
        except Exception as e:
            self.log_error(f"Failed to get availability zones: {e}")
            return ["nova"]  # Default zone
    
    def _select_flavor(self, flavors: List[Dict[str, Any]], role: str) -> Dict[str, Any]:
        """Select appropriate flavor based on role."""
        if role == "web":
            # Prefer smaller flavors for web servers
            web_flavors = [f for f in flavors if f["vcpus"] <= 2 and f["ram"] <= 4096]
            if web_flavors:
                return web_flavors[0]  # Smallest suitable flavor
        elif role == "database":
            # Prefer larger flavors for database servers
            db_flavors = [f for f in flavors if f["vcpus"] >= 2 and f["ram"] >= 4096]
            if db_flavors:
                return db_flavors[-1]  # Largest suitable flavor
        
        # Fallback to first available flavor
        return flavors[0] if flavors else {"id": "1", "name": "m1.tiny", "vcpus": 1, "ram": 512, "disk": 1}
    
    def _select_availability_zone(self, zones: List[str], vm_index: int) -> str:
        """Select availability zone for VM placement."""
        if not zones:
            return "nova"
        
        # Distribute VMs across zones
        zone_index = vm_index % len(zones)
        return zones[zone_index]
    
    def validate_vm_placement(self, vm_placement: Dict[str, Any]) -> bool:
        """
        Validate VM placement plan.
        
        Args:
            vm_placement: VM placement plan
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check if all required resources are available
            flavors = [vm["flavor_id"] for vm in vm_placement["vms"]]
            unique_flavors = set(flavors)
            
            # Get available flavors
            available_flavors = self._get_available_flavors()
            available_flavor_ids = {f["id"] for f in available_flavors}
            
            # Check if all required flavors are available
            for flavor_id in unique_flavors:
                if flavor_id not in available_flavor_ids:
                    self.log_error(f"Flavor {flavor_id} not available")
                    return False
            
            # Check if network exists
            network_id = vm_placement["network_id"]
            try:
                network = self.openstack.network.get_network(network_id)
                if not network:
                    self.log_error(f"Network {network_id} not found")
                    return False
            except Exception as e:
                self.log_error(f"Failed to validate network {network_id}: {e}")
                return False
            
            return True
            
        except Exception as e:
            self.log_error(f"Failed to validate VM placement: {e}")
            return False