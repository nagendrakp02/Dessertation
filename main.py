#!/usr/bin/env python3
"""
MCP-Enabled Multi-Agent Framework for Enhanced Service Orchestration in OpenStack Cloud Platform

Main entry point for the intelligent orchestration system.
"""

import asyncio
import logging
import sys
import os
from typing import Dict, Any
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from core.config import load_config
from core.orchestrator import OrchestratorAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('orchestrator.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

console = Console()


def print_banner():
    """Print application banner."""
    banner = """
    ██████╗ ██████╗ ██╗████████╗██╗ ██████╗ █████╗ ██╗     ███████╗██████╗ 
    ██╔══██╗██╔══██╗██║╚══██╔══╝██║██╔════╝██╔══██╗██║     ██╔════╝██╔══██╗
    ██████╔╝██████╔╝██║   ██║   ██║██║     ███████║██║     █████╗  ██████╔╝
    ██╔═══╝ ██╔══██╗██║   ██║   ██║██║     ██╔══██║██║     ██╔══╝  ██╔══██╗
    ██║     ██║  ██║██║   ██║   ██║╚██████╗██║  ██║███████╗███████╗██║  ██║
    ╚═╝     ╚═╝  ╚═╝╚═╝   ╚═╝   ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝
                                                                            
    MCP-Enabled Multi-Agent Framework for Enhanced Service Orchestration
    """
    console.print(Panel(banner, title="[bold blue]OpenStack Intelligent Orchestration[/bold blue]", border_style="blue"))


def print_help():
    """Print help information."""
    help_text = """
    [bold]Usage:[/bold]
        python main.py [command] [options]
    
    [bold]Commands:[/bold]
        deploy <request>    Deploy infrastructure from natural language request
        status              Show current deployment status
        clear               Clear MCP context
        test                Run system tests
        help                Show this help message
    
    [bold]Examples:[/bold]
        python main.py deploy "Deploy 2 web servers and 1 database with private network"
        python main.py status
        python main.py clear
    """
    console.print(Panel(help_text, title="Help", border_style="green"))


async def handle_deploy_command(orchestrator: OrchestratorAgent, request: str):
    """Handle deploy command."""
    console.print(Panel(f"[bold]Deploying Infrastructure[/bold]\nRequest: {request}", border_style="yellow"))
    
    try:
        result = await orchestrator.orchestrate_deployment(request)
        
        if result["status"] == "success":
            console.print("[green]✓ Deployment orchestrated successfully![/green]")
            
            # Display results
            table = Table(title="Deployment Summary")
            table.add_column("Component", style="cyan")
            table.add_column("Status", style="green")
            table.add_column("Details", style="white")
            
            table.add_row("Intent Parsing", "✓", f"Web: {result['infrastructure_requirements']['web_servers']}, DB: {result['infrastructure_requirements']['database_servers']}")
            table.add_row("Glance Agent", "✓", f"Image: {result['agent_results']['glance']['image']['name']}")
            table.add_row("Neutron Agent", "✓", f"Network: {result['agent_results']['neutron']['network']['network']['name']}")
            table.add_row("Nova Agent", "✓", f"VMs: {result['agent_results']['nova']['vm_placement']['total_vms']}")
            table.add_row("Heat Template", "✓", f"Resources: {result['heat_template']['outputs']['network_id']['value']['get_attr'][0]}")
            
            console.print(table)
            
        else:
            console.print(f"[red]✗ Deployment failed: {result['message']}[/red]")
            
    except KeyboardInterrupt:
        console.print("[yellow]Deployment interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]✗ Error during deployment: {e}[/red]")


async def handle_status_command(orchestrator: OrchestratorAgent):
    """Handle status command."""
    console.print("[bold]Current Deployment Status:[/bold]")
    
    status = orchestrator.get_deployment_status()
    
    if not status:
        console.print("[yellow]No active deployment found[/yellow]")
        return
    
    table = Table(title="MCP Context Status")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Details", style="white")
    
    for key, value in status.items():
        if isinstance(value, dict) and "status" in value:
            table.add_row(key, value["status"], str(value.get("details", "")))
        else:
            table.add_row(key, "Available", str(value))
    
    console.print(table)


async def handle_clear_command(orchestrator: OrchestratorAgent):
    """Handle clear command."""
    console.print("[bold]Clearing MCP context...[/bold]")
    
    if orchestrator.clear_context():
        console.print("[green]✓ MCP context cleared successfully[/green]")
    else:
        console.print("[red]✗ Failed to clear MCP context[/red]")


async def handle_test_command(orchestrator: OrchestratorAgent):
    """Handle test command."""
    console.print("[bold]Running System Tests...[/bold]")
    
    # Test 1: Intent parsing
    console.print("[bold]Test 1: Intent Parsing[/bold]")
    test_request = "Deploy 2 web servers and 1 database with private network"
    requirements = orchestrator.intent_parser.parse_intent(test_request)
    console.print(f"✓ Parsed: {requirements}")
    
    # Test 2: LLM availability
    console.print("[bold]Test 2: LLM Availability[/bold]")
    llm_available = orchestrator.intent_parser.llm_client.is_available()
    console.print(f"LLM Available: {'✓' if llm_available else '✗'}")
    
    # Test 3: MCP connectivity
    console.print("[bold]Test 3: MCP Connectivity[/bold]")
    mcp_keys = orchestrator.mcp_client.list_context_keys()
    console.print(f"MCP Keys: {len(mcp_keys)} found")
    
    console.print("[green]✓ System tests completed[/green]")


async def main():
    """Main application entry point."""
    print_banner()
    
    # Load configuration
    try:
        config = load_config()
        console.print(f"[green]✓ Configuration loaded[/green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to load configuration: {e}[/red]")
        console.print("Please check your .env file and environment variables.")
        return
    
    # Initialize orchestrator
    try:
        orchestrator = OrchestratorAgent(config)
        console.print(f"[green]✓ Orchestrator initialized[/green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to initialize orchestrator: {e}[/red]")
        return
    
    # Handle command line arguments
    if len(sys.argv) < 2:
        print_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "help":
        print_help()
    elif command == "deploy":
        if len(sys.argv) < 3:
            console.print("[red]✗ Please provide a deployment request[/red]")
            console.print("Example: python main.py deploy \"Deploy 2 web servers and 1 database\"")
            return
        
        request = " ".join(sys.argv[2:])
        await handle_deploy_command(orchestrator, request)
    elif command == "status":
        await handle_status_command(orchestrator)
    elif command == "clear":
        await handle_clear_command(orchestrator)
    elif command == "test":
        await handle_test_command(orchestrator)
    else:
        console.print(f"[red]✗ Unknown command: {command}[/red]")
        print_help()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Application interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Fatal error: {e}[/red]")
        sys.exit(1)