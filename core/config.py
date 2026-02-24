import os
from typing import Optional
from pydantic import BaseModel, Field


class OpenStackConfig(BaseModel):
    """OpenStack authentication and connection configuration."""
    auth_url: str = Field(..., description="OpenStack authentication URL")
    username: str = Field(..., description="OpenStack username")
    password: str = Field(..., description="OpenStack password")
    project_name: str = Field(..., description="OpenStack project name")
    user_domain_id: str = Field(default="default", description="User domain ID")
    project_domain_id: str = Field(default="default", description="Project domain ID")
    region_name: str = Field(default="RegionOne", description="OpenStack region name")
    interface: str = Field(default="public", description="OpenStack interface type")
    identity_api_version: str = Field(default="3", description="Identity API version")


class LLMConfig(BaseModel):
    """LLM configuration for intent understanding."""
    provider: str = Field(default="ollama", description="LLM provider (ollama, openai)")
    model: str = Field(default="llama3", description="LLM model name")
    ollama_host: str = Field(default="http://localhost:11434", description="Ollama host URL")
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")


class MCPConfig(BaseModel):
    """MCP server configuration."""
    host: str = Field(default="localhost", description="MCP server host")
    port: int = Field(default=8080, description="MCP server port")
    log_level: str = Field(default="INFO", description="MCP server log level")


class AppConfig(BaseModel):
    """Main application configuration."""
    debug: bool = Field(default=True, description="Debug mode")
    log_level: str = Field(default="INFO", description="Application log level")
    openstack: OpenStackConfig
    llm: LLMConfig
    mcp: MCPConfig


def load_config() -> AppConfig:
    """Load configuration from environment variables."""
    return AppConfig(
        debug=os.getenv("DEBUG", "true").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        openstack=OpenStackConfig(
            auth_url=os.getenv("OS_AUTH_URL", ""),
            username=os.getenv("OS_USERNAME", ""),
            password=os.getenv("OS_PASSWORD", ""),
            project_name=os.getenv("OS_PROJECT_NAME", ""),
            user_domain_id=os.getenv("OS_USER_DOMAIN_ID", "default"),
            project_domain_id=os.getenv("OS_PROJECT_DOMAIN_ID", "default"),
            region_name=os.getenv("OS_REGION_NAME", "RegionOne"),
            interface=os.getenv("OS_INTERFACE", "public"),
            identity_api_version=os.getenv("OS_IDENTITY_API_VERSION", "3"),
        ),
        llm=LLMConfig(
            provider=os.getenv("LLM_PROVIDER", "ollama"),
            model=os.getenv("LLM_MODEL", "llama3"),
            ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
        ),
        mcp=MCPConfig(
            host=os.getenv("MCP_SERVER_HOST", "localhost"),
            port=int(os.getenv("MCP_SERVER_PORT", "8080")),
            log_level=os.getenv("MCP_SERVER_LOG_LEVEL", "INFO"),
        ),
    )