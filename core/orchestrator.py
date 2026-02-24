import asyncio
import logging
from typing import Dict, Any, Optional, List
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, TaskID

from .config import AppConfig
from .mcp_client import MCPClient
from .intent_parser import IntentParser
from .heat_generator import HeatTemplateGenerator
from .llm_client import LLMClient

from agents.glance_agent import GlanceAgent
from agents.neutron_agent import NeutronAgent
from agents.nova_agent import NovaAgent

console = Console()
logger = logging.getLogger(__name__)


class OrchestratorAgent:
    """Central orchestrator agent that coordinates all specialized agents."""
    
    def __init__(self, config: AppConfig):
        self.config = config
        self.mcp_client = MCPClient(
            host=config.mcp.host,
            port=config.mcp.port
        )
        self.intent_parser = IntentParser(config.llm)
        self.heat_generator = HeatTemplateGenerator(config)
        
        # Initialize specialized agents
        self.glance_agent = GlanceAgent(config, self.mcp_client)
        self.neutron_agent = NeutronAgent(config, self.mcp_client)
        self.nova_agent = NovaAgent(config, self.mcp_client)
        
        self.progress = Progress()
        self.progress_task: Optional[TaskID] = None
        
    async def orchestrate_deployment(self, user_request: str) -> Dict[str, Any]:
        """
        Orchestrate the complete deployment process.
        
        Args:
            user_request: Natural language infrastructure request
            
        Returns:
            Deployment result
        """
        try:
            console.print(Panel(f"[bold blue]Starting Intelligent Orchestration[/bold blue]\nRequest: {user_request}"))
            
            # Step 1: Parse intent
            console.print("[bold]Step 1: Parsing user intent...[/bold]")
            infrastructure_requirements = self.intent_parser.parse_intent(user_request)
            
            # Update MCP context with requirements
            self.mcp_client.set_context("infrastructure_requirements", infrastructure_requirements)
            self.mcp_client.update_deployment_status("parsing_intent", infrastructure_requirements)
            
            console.print(f"✓ Parsed requirements: {infrastructure_requirements}")
            
            # Step 2: Coordinate specialized agents
            console.print("[bold]Step 2: Coordinating specialized agents...[/bold]")
            
            # Start progress tracking
            with Progress() as progress:
                task = progress.add_task("[cyan]Executing agent coordination...", total=100)
                
                # Execute agents in sequence with coordination
                agent_results = await self._execute_agent_coordination(progress, task)
                
                if agent_results["status"] == "failed":
                    return {
                        "status": "failed",
                        "message": "Agent coordination failed",
                        "details": agent_results
                    }
            
            # Step 3: Generate Heat template
            console.print("[bold]Step 3: Generating Heat template...[/bold]")
            heat_template = await self._generate_heat_template()
            
            if not heat_template:
                return {
                    "status": "failed",
                    "message": "Failed to generate Heat template"
                }
            
            # Step 4: Execute deployment
            console.print("[bold]Step 4: Executing deployment...[/bold]")
            deployment_result = await self._execute_deployment(heat_template)
            
            # Final result
            result = {
                "status": deployment_result["status"],
                "message": deployment_result["message"],
                "infrastructure_requirements": infrastructure_requirements,
                "agent_results": agent_results,
                "heat_template": heat_template,
                "deployment_details": deployment_result.get("details", {})
            }
            
            # Update final status
            self.mcp_client.update_deployment_status(
                "completed" if result["status"] == "success" else "failed",
                result
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Orchestration failed: {e}")
            self.mcp_client.update_deployment_status("failed", {"error": str(e)})
            return {
                "status": "failed",
                "message": f"Orchestration failed: {str(e)}"
            }
    
    async def _execute_agent_coordination(self, progress: Progress, task: TaskID) -> Dict[str, Any]:
        """Execute coordination between specialized agents."""
        try:
            # Update MCP with current step
            self.mcp_client.update_deployment_status("agent_coordination", {"step": "starting"})
            
            # Step 1: Glance Agent (Image selection)
            progress.update(task, description="[cyan]Glance Agent: Selecting image...[/cyan]", advance=20)
            glance_result = await self.glance_agent.execute({
                "infrastructure_requirements": self.mcp_client.get_context("infrastructure_requirements")
            })
            
            if glance_result["status"] != "success":
                return {
                    "status": "failed",
                    "agent": "glance",
                    "error": glance_result.get("message", "Glance agent failed")
                }
            
            progress.update(task, description="[cyan]Neutron Agent: Setting up network...[/cyan]", advance=30)
            
            # Step 2: Neutron Agent (Network setup)
            neutron_result = await self.neutron_agent.execute({
                "infrastructure_requirements": self.mcp_client.get_context("infrastructure_requirements")
            })
            
            if neutron_result["status"] != "success":
                return {
                    "status": "failed",
                    "agent": "neutron",
                    "error": neutron_result.get("message", "Neutron agent failed")
                }
            
            progress.update(task, description="[cyan]Nova Agent: Planning VM placement...[/cyan]", advance=30)
            
            # Step 3: Nova Agent (VM placement)
            nova_result = await self.nova_agent.execute({
                "infrastructure_requirements": self.mcp_client.get_context("infrastructure_requirements")
            })
            
            if nova_result["status"] != "success":
                return {
                    "status": "failed",
                    "agent": "nova",
                    "error": nova_result.get("message", "Nova agent failed")
                }
            
            progress.update(task, description="[green]Agent coordination completed[/green]", advance=20)
            
            # Validate all agent results
            deployment_state = self.mcp_client.get_deployment_state()
            
            return {
                "status": "success",
                "glance": glance_result,
                "neutron": neutron_result,
                "nova": nova_result,
                "deployment_state": deployment_state
            }
            
        except Exception as e:
            logger.error(f"Agent coordination failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    async def _generate_heat_template(self) -> Optional[Dict[str, Any]]:
        """Generate Heat template from agent results."""
        try:
            deployment_state = self.mcp_client.get_deployment_state()
            
            # Extract required data from MCP context
            infrastructure_requirements = deployment_state.get("infrastructure_requirements", {})
            selected_image = deployment_state.get("selected_image")
            network_config = deployment_state.get("network_config")
            vm_placement = deployment_state.get("vm_placement")
            
            if not all([selected_image, network_config, vm_placement]):
                logger.error("Missing required data for Heat template generation")
                return None
            
            # Generate Heat template
            heat_template = self.heat_generator.generate_template(
                infrastructure_requirements=infrastructure_requirements,
                selected_image=selected_image,
                network_config=network_config,
                vm_placement=vm_placement
            )
            
            if heat_template:
                # Store template in MCP context
                self.mcp_client.set_context("heat_template", heat_template)
                return heat_template
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to generate Heat template: {e}")
            return None
    
    async def _execute_deployment(self, heat_template: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the actual deployment using Heat template."""
        try:
            # This would integrate with OpenStack Heat
            # For now, we'll simulate the deployment
            console.print("[yellow]Note: Heat template generation completed. Actual deployment would use OpenStack Heat.[/yellow]")
            
            # In a real implementation, this would:
            # 1. Connect to OpenStack Heat
            # 2. Create stack with the generated template
            # 3. Monitor deployment progress
            # 4. Return deployment status
            
            return {
                "status": "success",
                "message": "Heat template generated successfully (simulated deployment)",
                "details": {
                    "template_size": len(str(heat_template)),
                    "resources_count": len(heat_template.get("resources", {})),
                    "note": "Actual deployment would be executed via OpenStack Heat"
                }
            }
            
        except Exception as e:
            logger.error(f"Deployment execution failed: {e}")
            return {
                "status": "failed",
                "message": f"Deployment execution failed: {str(e)}"
            }
    
    def get_deployment_status(self) -> Dict[str, Any]:
        """Get current deployment status from MCP."""
        return self.mcp_client.get_deployment_state()
    
    def clear_context(self) -> bool:
        """Clear all MCP context."""
        return self.mcp_client.clear_context()