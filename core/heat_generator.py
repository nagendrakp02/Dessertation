import logging
from typing import Dict, Any, Optional, List
from rich.console import Console

from .config import AppConfig

console = Console()
logger = logging.getLogger(__name__)


class HeatTemplateGenerator:
    """Generate Heat templates from infrastructure requirements and agent results."""
    
    def __init__(self, config: AppConfig):
        self.config = config
    
    def generate_template(self, 
                         infrastructure_requirements: Dict[str, Any],
                         selected_image: Dict[str, Any],
                         network_config: Dict[str, Any],
                         vm_placement: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Generate a complete Heat template.
        
        Args:
            infrastructure_requirements: Parsed infrastructure requirements
            selected_image: Selected image from Glance agent
            network_config: Network configuration from Neutron agent
            vm_placement: VM placement plan from Nova agent
            
        Returns:
            Generated Heat template as dictionary
        """
        try:
            # Build Heat template structure
            heat_template = {
                "heat_template_version": "2015-10-15",
                "description": "AI-Generated Infrastructure Template",
                "parameters": self._generate_parameters(infrastructure_requirements),
                "resources": self._generate_resources(
                    infrastructure_requirements,
                    selected_image,
                    network_config,
                    vm_placement
                ),
                "outputs": self._generate_outputs(vm_placement)
            }
            
            console.print("[green]✓ Heat template generated successfully[/green]")
            return heat_template
            
        except Exception as e:
            logger.error(f"Failed to generate Heat template: {e}")
            return None
    
    def _generate_parameters(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Heat template parameters."""
        return {
            "image_id": {
                "type": "string",
                "description": "Image ID for VMs",
                "default": requirements.get("image", "ubuntu")
            },
            "flavor": {
                "type": "string",
                "description": "Instance type for VMs",
                "default": "m1.small"
            },
            "key_name": {
                "type": "string",
                "description": "SSH key name",
                "default": "default"
            },
            "network_name": {
                "type": "string",
                "description": "Network name",
                "default": "private"
            }
        }
    
    def _generate_resources(self, 
                           requirements: Dict[str, Any],
                           selected_image: Dict[str, Any],
                           network_config: Dict[str, Any],
                           vm_placement: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Heat template resources."""
        resources = {}
        
        # Add network resources if not already created
        network = network_config.get("network", {})
        subnet = network_config.get("subnet", {})
        
        # Network resources
        if network.get("type") == "private":
            resources["private_network"] = {
                "type": "OS::Neutron::Net",
                "properties": {
                    "name": network.get("name", "private-network"),
                    "admin_state_up": True
                }
            }
            
            resources["private_subnet"] = {
                "type": "OS::Neutron::Subnet",
                "properties": {
                    "name": subnet.get("name", "private-subnet"),
                    "network_id": {"get_resource": "private_network"},
                    "cidr": subnet.get("cidr", "192.168.1.0/24"),
                    "gateway_ip": subnet.get("gateway_ip", "192.168.1.1"),
                    "enable_dhcp": True,
                    "ip_version": 4
                }
            }
        
        # Security groups
        security_groups = network_config.get("security_groups", [])
        for i, sg in enumerate(security_groups):
            resources[f"security_group_{i}"] = {
                "type": "OS::Neutron::SecurityGroup",
                "properties": {
                    "name": sg.get("name", f"sg-{i}"),
                    "description": sg.get("description", "Auto-generated security group"),
                    "rules": self._generate_security_group_rules(sg.get("name", ""))
                }
            }
        
        # VM resources
        vms = vm_placement.get("vms", [])
        for vm in vms:
            vm_name = vm["name"]
            resources[vm_name] = {
                "type": "OS::Nova::Server",
                "properties": {
                    "name": vm_name,
                    "image": selected_image["id"],
                    "flavor": vm["flavor_id"],
                    "networks": [
                        {
                            "network": network["id"],
                            "port": {"get_resource": f"{vm_name}_port"}
                        }
                    ],
                    "security_groups": vm.get("security_groups", []),
                    "availability_zone": vm.get("availability_zone", "nova")
                }
            }
            
            # Create port for each VM
            resources[f"{vm_name}_port"] = {
                "type": "OS::Neutron::Port",
                "properties": {
                    "network_id": network["id"],
                    "security_groups": vm.get("security_groups", [])
                }
            }
        
        # Floating IP for web servers (if public network)
        if network.get("type") == "public":
            for vm in vms:
                if vm.get("role") == "web":
                    resources[f"{vm['name']}_floating_ip"] = {
                        "type": "OS::Neutron::FloatingIP",
                        "properties": {
                            "floating_network_id": network_config.get("router", {}).get("external_network_id"),
                            "port_id": {"get_resource": f"{vm['name']}_port"}
                        }
                    }
        
        return resources
    
    def _generate_security_group_rules(self, sg_name: str) -> List[Dict[str, Any]]:
        """Generate security group rules based on group name."""
        rules = []
        
        # Default rules for all security groups
        default_rules = [
            {
                "direction": "ingress",
                "ethertype": "IPv4",
                "protocol": "tcp",
                "port_range_min": 22,
                "port_range_max": 22,
                "remote_ip_prefix": "0.0.0.0/0"
            }
        ]
        
        if "database" in sg_name.lower():
            # Database-specific rules
            db_rules = [
                {
                    "direction": "ingress",
                    "ethertype": "IPv4",
                    "protocol": "tcp",
                    "port_range_min": 3306,
                    "port_range_max": 3306,
                    "remote_ip_prefix": "192.168.1.0/24"
                },
                {
                    "direction": "ingress",
                    "ethertype": "IPv4",
                    "protocol": "tcp",
                    "port_range_min": 5432,
                    "port_range_max": 5432,
                    "remote_ip_prefix": "192.168.1.0/24"
                }
            ]
            return default_rules + db_rules
        else:
            # Web server rules
            web_rules = [
                {
                    "direction": "ingress",
                    "ethertype": "IPv4",
                    "protocol": "tcp",
                    "port_range_min": 80,
                    "port_range_max": 80,
                    "remote_ip_prefix": "0.0.0.0/0"
                },
                {
                    "direction": "ingress",
                    "ethertype": "IPv4",
                    "protocol": "tcp",
                    "port_range_min": 443,
                    "port_range_max": 443,
                    "remote_ip_prefix": "0.0.0.0/0"
                }
            ]
            return default_rules + web_rules
    
    def _generate_outputs(self, vm_placement: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Heat template outputs."""
        outputs = {}
        
        vms = vm_placement.get("vms", [])
        for vm in vms:
            vm_name = vm["name"]
            outputs[f"{vm_name}_ip"] = {
                "description": f"IP address of {vm_name}",
                "value": {
                    "get_attr": [vm_name, "first_address"]
                }
            }
            
            outputs[f"{vm_name}_id"] = {
                "description": f"ID of {vm_name}",
                "value": {
                    "get_resource": vm_name
                }
            }
        
        # Network outputs
        outputs["network_id"] = {
            "description": "Network ID",
            "value": {
                "get_attr": ["private_network", "id"]
            }
        }
        
        outputs["subnet_id"] = {
            "description": "Subnet ID",
            "value": {
                "get_attr": ["private_subnet", "id"]
            }
        }
        
        return outputs
    
    def validate_template(self, template: Dict[str, Any]) -> bool:
        """Validate generated Heat template structure."""
        try:
            required_sections = ["heat_template_version", "description", "resources"]
            
            for section in required_sections:
                if section not in template:
                    logger.error(f"Missing required section: {section}")
                    return False
            
            if not template["resources"]:
                logger.error("No resources defined in template")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Template validation failed: {e}")
            return False
    
    def export_template(self, template: Dict[str, Any], filename: str) -> bool:
        """Export Heat template to file."""
        try:
            import yaml
            
            with open(filename, 'w') as f:
                yaml.dump(template, f, default_flow_style=False, indent=2)
            
            console.print(f"[green]✓ Heat template exported to {filename}[/green]")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export template: {e}")
            return False