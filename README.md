# MCP-Enabled Multi-Agent Framework for Enhanced Service Orchestration in OpenStack Cloud Platform

## 🎯 Research Project Overview

This project implements an AI-driven service orchestration framework for OpenStack cloud platform that operates autonomously and intelligently using Model Context Protocol (MCP) for inter-agent communication.

### 📋 Problem Statement

Existing OpenStack orchestration mechanisms rely on static Heat templates and predefined workflows, requiring significant manual intervention. This project addresses the need for an intelligent orchestration system that can:

- Understand user intent through natural language
- Reason over infrastructure requirements
- Coordinate multiple OpenStack services autonomously
- Support scalable, efficient, and reliable cloud service deployment

### 🎯 Research Objectives

1. **Objective 2**: Develop specialized AI agents for key OpenStack components
   - Nova Agent: Compute resource selection & VM placement
   - Neutron Agent: Network configuration & security orchestration  
   - Glance Agent: Image selection & validation

2. **Objective 3**: Implement Model Context Protocol (MCP) for inter-agent communication
   - Enable shared context and coordinated task execution
   - Improve service orchestration efficiency across Nova, Neutron, and Glance

## 🏗 Architecture

```
User (Natural Language Request)
        ↓
Intent Understanding (LLM)
        ↓
Orchestrator Agent (Controller Brain)
        ↓
MCP (Model Context Protocol Layer)
        ↓
Specialized Agents
    ├── Nova Agent (Compute)
    ├── Neutron Agent (Network)
    └── Glance Agent (Image)
        ↓
Heat Template Generator
        ↓
OpenStack Heat Engine
        ↓
OpenStack Services
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- OpenStack environment with Nova, Neutron, Glance, and Heat services
- Ollama (for local LLM) or OpenAI API key

### Installation

1. **Clone and setup the project:**
```bash
cd mcp-openstack-orchestrator
pip install -r requirements.txt
```

2. **Configure OpenStack credentials:**
```bash
cp .env.example .env
# Edit .env with your OpenStack credentials
```

3. **Start the MCP server:**
```bash
python mcp_server.py --host localhost --port 8080
```

4. **Run the orchestrator:**
```bash
python main.py deploy "Deploy 2 web servers and 1 database with private network"
```

### Configuration

Create a `.env` file with your OpenStack credentials:

```bash
# OpenStack Configuration
OS_AUTH_URL=http://10.0.2.15/identity
OS_USERNAME=admin
OS_PASSWORD=stack
OS_PROJECT_NAME=demo
OS_USER_DOMAIN_ID=default
OS_PROJECT_DOMAIN_ID=default
OS_REGION_NAME=RegionOne
OS_INTERFACE=public
OS_IDENTITY_API_VERSION=3

# LLM Configuration
LLM_PROVIDER=ollama
LLM_MODEL=llama3
OLLAMA_HOST=http://localhost:11434

# MCP Server Configuration
MCP_SERVER_HOST=localhost
MCP_SERVER_PORT=8080
```

## 📖 Usage Examples

### Basic Deployment
```bash
python main.py deploy "Deploy 2 web servers and 1 database with private network"
```

### Check Deployment Status
```bash
python main.py status
```

### Run System Tests
```bash
python main.py test
```

### Clear MCP Context
```bash
python main.py clear
```

## 🧠 Components

### Core Components

- **Intent Parser**: Converts natural language to structured infrastructure requirements
- **LLM Client**: Interfaces with local (Ollama) or cloud (OpenAI) LLMs
- **MCP Client**: Manages shared context and inter-agent communication
- **Orchestrator**: Coordinates specialized agents and manages workflow

### Specialized Agents

- **Glance Agent**: Handles image selection and validation
- **Neutron Agent**: Manages network topology and security groups
- **Nova Agent**: Plans VM placement and resource allocation

### Utilities

- **Heat Template Generator**: Creates OpenStack Heat templates from agent results
- **Configuration Manager**: Handles environment variables and settings

## 🔬 Research Features

### Model Context Protocol (MCP)

The MCP layer enables:
- **Shared Memory**: Agents can read/write context for coordination
- **State Management**: Track deployment progress across agents
- **Communication**: Structured data exchange between specialized agents

### Multi-Agent Coordination

- **Sequential Execution**: Agents execute in optimal order
- **Context Sharing**: Results from one agent inform the next
- **Error Handling**: Graceful failure and recovery mechanisms

### Intelligent Orchestration

- **Natural Language Processing**: Understand user intent
- **Resource Optimization**: Smart placement and sizing decisions
- **Validation**: Ensure infrastructure requirements are met

## 📊 Evaluation Metrics

The framework will be evaluated against:
- **Deployment Time**: Time from request to ready infrastructure
- **Resource Utilization**: Efficiency of resource allocation
- **Scalability**: Performance under varying loads
- **Success Rate**: Percentage of successful deployments

## 🛠 Development

### Project Structure
```
mcp-openstack-orchestrator/
├── core/           # Core orchestration logic
├── agents/         # Specialized agent implementations
├── utils/          # Utility functions
├── tests/          # Test suite
├── docs/           # Documentation
├── main.py         # CLI interface
└── mcp_server.py   # MCP server implementation
```

### Testing
```bash
python main.py test
```

### Development Server
```bash
# Start MCP server in development mode
python mcp_server.py --log-level debug

# Run orchestrator with verbose output
DEBUG=true python main.py deploy "your request"
```

## 🔒 Security Considerations

- **Credential Management**: Secure storage of OpenStack credentials
- **Network Security**: Proper security group configuration
- **Access Control**: Role-based permissions for infrastructure operations
- **Audit Logging**: Track all orchestration activities

## 📚 Documentation

- [Architecture Overview](docs/architecture.md)
- [Agent Implementation](docs/agents.md)
- [MCP Protocol](docs/mcp.md)
- [API Reference](docs/api.md)
- [Configuration Guide](docs/configuration.md)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is part of academic research and should be used in accordance with applicable licenses.

## 🙏 Acknowledgments

This implementation demonstrates the research concepts for MCP-enabled multi-agent orchestration in OpenStack environments.