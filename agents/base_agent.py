import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from rich.console import Console
from rich.panel import Panel

from core.mcp_client import MCPClient
from core.config import AppConfig

console = Console()
logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all specialized agents."""
    
    def __init__(self, agent_name: str, config: AppConfig, mcp_client: MCPClient):
        self.agent_name = agent_name
        self.config = config
        self.mcp_client = mcp_client
        self.logger = logging.getLogger(f"{__name__}.{agent_name}")
        
    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's main task.
        
        Args:
            context: Shared context from MCP
            
        Returns:
            Agent's result and updated context
        """
        pass
    
    def log_info(self, message: str):
        """Log info message with agent prefix."""
        self.logger.info(f"[{self.agent_name}] {message}")
        console.print(f"[blue][{self.agent_name}][/blue] {message}")
    
    def log_success(self, message: str):
        """Log success message with agent prefix."""
        self.logger.info(f"[{self.agent_name}] {message}")
        console.print(f"[green][{self.agent_name}][/green] {message}")
    
    def log_error(self, message: str):
        """Log error message with agent prefix."""
        self.logger.error(f"[{self.agent_name}] {message}")
        console.print(f"[red][{self.agent_name}][/red] {message}")
    
    def log_warning(self, message: str):
        """Log warning message with agent prefix."""
        self.logger.warning(f"[{self.agent_name}] {message}")
        console.print(f"[yellow][{self.agent_name}][/yellow] {message}")
    
    def update_context(self, key: str, value: Any) -> bool:
        """Update MCP context with agent's result."""
        return self.mcp_client.set_context(key, value)
    
    def get_context(self, key: str) -> Optional[Any]:
        """Get value from MCP context."""
        return self.mcp_client.get_context(key)
    
    def get_deployment_state(self) -> Dict[str, Any]:
        """Get current deployment state from MCP."""
        return self.mcp_client.get_deployment_state()