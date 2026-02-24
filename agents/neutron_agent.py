import logging
from typing import Dict, Any, Optional, List
from rich.console import Console
from rich.panel import Panel

from .base_agent import BaseAgent
from core.mcp_client import MCPClient
from core.config import AppConfig

console = Console()
logger = logging.getLogger(__name__)


class NeutronAgent(BaseAgent):
    """Specialized agent for Neutron (Networking) operations."""
    
    def __init__(self, config: AppConfig, mcp_client: MCPClient):
        super().__init__("NeutronAgent", config, mcp_client)
        self.openstack = None
        
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Neutron agent tasks.
        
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
            network_type = requirements.get("network", "private")
            web_servers = requirements.get("web_servers", 1)
            database_servers = requirements.get("database_servers", 0)
            
            self.log_info(f"Setting up {network_type} network for {web_servers} web servers and {database_servers} database servers...")
            
            # Create network configuration
            network_config = await self._create_network_topology(network_type, web_servers, database_servers)
            
            if network_config:
                self.log_success(f"Network topology created successfully")
                
                # Update MCP context
                self.update_context("network_config", network_config)
                self.update_context("network_validation", {"status": "success", "network_id": network_config["network"]["id"]})
                
                return {
                    "status": "success",
                    "network": network_config,
                    "message": "Network topology created successfully"
                }
            else:
                self.log_error("Failed to create network topology")
                return {
                    "status": "failed",
                    "message": "Failed to create network topology"
                }
                
        except Exception as e:
            self.log_error(f"Neutron agent execution failed: {e}")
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
    
    async def _create_network_topology(self, network_type: str, web_servers: int, database_servers: int) -> Optional[Dict[str, Any]]:
        """Create network topology based on requirements."""
        try:
            # Check if network already exists
            existing_network = self._get_existing_network(network_type)
            if existing_network:
                self.log_info(f"Using existing {network_type} network: {existing_network['name']}")
                return {
                    "network": existing_network,
                    "subnet": self._get_network_subnet(existing_network['id']),
                    "security_groups": self._get_default_security_groups()
                }
            
            # Create new network
            network_name = f"{network_type}-network-{self._get_timestamp_suffix()}"
            network = self.openstack.network.create_network(
                name=network_name,
                admin_state_up=True
            )
            
            self.log_info(f"Created network: {network.name}")
            
            # Create subnet
            subnet = self.openstack.network.create_subnet(
                name=f"{network_name}-subnet",
                network_id=network.id,
                cidr="192.168.1.0/24",
                ip_version=4,
                gateway_ip="192.168.1.1",
                enable_dhcp=True
            )
            
            self.log_info(f"Created subnet: {subnet.name}")
            
            # Create security groups
            security_groups = self._create_security_groups(network_type, web_servers, database_servers)
            
            # Create router for public networks
            router = None
            if network_type == "public":
                router = self._create_public_router(network.id, subnet.id)
            
            return {
                "network": {
                    "id": network.id,
                    "name": network.name,
                    "type": network_type
                },
                "subnet": {
                    "id": subnet.id,
                    "name": subnet.name,
                    "cidr": subnet.cidr,
                    "gateway_ip": subnet.gateway_ip
                },
                "security_groups": security_groups,
                "router": router
            }
            
        except Exception as e:
            self.log_error(f"Failed to create network topology: {e}")
            return None
    
    def _get_existing_network(self, network_type: str) -> Optional[Dict[str, Any]]:
        """Get existing network of specified type."""
        try:
            networks = list(self.openstack.network.networks())
            
            for network in networks:
                if network_type in network.name.lower():
                    return {
                        "id": network.id,
                        "name": network.name,
                        "status": network.status,
                        "router_external": network.is_router_external
                    }
            
            return None
            
        except Exception as e:
            self.log_error(f"Failed to get existing networks: {e}")
            return None
    
    def _get_network_subnet(self, network_id: str) -> Optional[Dict[str, Any]]:
        """Get subnet for a network."""
        try:
            subnets = list(self.openstack.network.subnets(network_id=network_id))
            if subnets:
                subnet = subnets[0]
                return {
                    "id": subnet.id,
                    "name": subnet.name,
                    "cidr": subnet.cidr,
                    "gateway_ip": subnet.gateway_ip
                }
            return None
            
        except Exception as e:
            self.log_error(f"Failed to get subnet for network {network_id}: {e}")
            return None
    
    def _create_security_groups(self, network_type: str, web_servers: int, database_servers: int) -> List[Dict[str, Any]]:
        """Create security groups for the network."""
        security_groups = []
        
        try:
            # Create default security group
            default_sg = self.openstack.network.create_security_group(
                name=f"default-sg-{self._get_timestamp_suffix()}",
                description="Default security group for deployment"
            )
            
            # Add default rules
            self._add_security_group_rule(default_sg.id, "ingress", "tcp", 22, 22, "0.0.0.0/0")
            self._add_security_group_rule(default_sg.id, "ingress", "tcp", 80, 80, "0.0.0.0/0")
            self._add_security_group_rule(default_sg.id, "ingress", "tcp", 443, 443, "0.0.0.0/0")
            
            security_groups.append({
                "id": default_sg.id,
                "name": default_sg.name,
                "description": default_sg.description
            })
            
            # Create database security group if needed
            if database_servers > 0:
                db_sg = self.openstack.network.create_security_group(
                    name=f"database-sg-{self._get_timestamp_suffix()}",
                    description="Security group for database servers"
                )
                
                # Allow only internal traffic to database
                self._add_security_group_rule(db_sg.id, "ingress", "tcp", 3306, 3306, "192.168.1.0/24")
                self._add_security_group_rule(db_sg.id, "ingress", "tcp", 5432, 5432, "192.168.1.0/24")
                
                security_groups.append({
                    "id": db_sg.id,
                    "name": db_sg.name,
                    "description": db_sg.description
                })
            
            self.log_info(f"Created {len(security_groups)} security groups")
            return security_groups
            
        except Exception as e:
            self.log_error(f"Failed to create security groups: {e}")
            return []
    
    def _add_security_group_rule(self, sg_id: str, direction: str, protocol: str, port_min: int, port_max: int, remote_ip: str):
        """Add a security group rule."""
        try:
            self.openstack.network.create_security_group_rule(
                security_group_id=sg_id,
                direction=direction,
                protocol=protocol,
                port_range_min=port_min,
                port_range_max=port_max,
                remote_ip_prefix=remote_ip
            )
        except Exception as e:
            self.log_warning(f"Failed to add security group rule: {e}")
    
    def _create_public_router(self, network_id: str, subnet_id: str) -> Optional[Dict[str, Any]]:
        """Create router for public network."""
        try:
            # Get external network
            external_networks = [net for net in self.openstack.network.networks() if net.is_router_external]
            if not external_networks:
                self.log_warning("No external network found for public router")
                return None
            
            external_network = external_networks[0]
            
            # Create router
            router = self.openstack.network.create_router(
                name=f"public-router-{self._get_timestamp_suffix()}",
                external_gateway_info={"network_id": external_network.id}
            )
            
            # Add interface to router
            self.openstack.network.add_interface_to_router(router.id, subnet_id=subnet_id)
            
            self.log_info(f"Created public router: {router.name}")
            
            return {
                "id": router.id,
                "name": router.name,
                "external_network_id": external_network.id
            }
            
        except Exception as e:
            self.log_error(f"Failed to create public router: {e}")
            return None
    
    def _get_default_security_groups(self) -> List[Dict[str, Any]]:
        """Get default security groups."""
        try:
            security_groups = list(self.openstack.network.security_groups())
            return [
                {
                    "id": sg.id,
                    "name": sg.name,
                    "description": sg.description
                }
                for sg in security_groups
                if sg.name in ["default", "allow-all"]
            ]
        except Exception as e:
            self.log_error(f"Failed to get default security groups: {e}")
            return []
    
    def _get_timestamp_suffix(self) -> str:
        """Get timestamp suffix for unique naming."""
        import datetime
        return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")