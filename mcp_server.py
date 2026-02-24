#!/usr/bin/env python3
"""
MCP (Model Context Protocol) Server

Provides shared context storage and coordination for multi-agent communication.
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="MCP Server",
    description="Model Context Protocol Server for multi-agent coordination",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory context storage (in production, use Redis or database)
context_store: Dict[str, Any] = {}
deployment_state: Dict[str, Any] = {}


class ContextRequest(BaseModel):
    key: str
    value: Any


class ContextResponse(BaseModel):
    key: str
    value: Any
    success: bool


class StatusResponse(BaseModel):
    status: str
    message: str
    details: Dict[str, Any]


@app.on_event("startup")
async def startup_event():
    """Initialize MCP server."""
    logger.info("MCP Server starting up...")
    # Initialize with some default context if needed
    context_store["system_status"] = "active"
    logger.info("MCP Server ready")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("MCP Server shutting down...")


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "MCP Server is running", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "context_size": len(context_store),
        "deployment_state": len(deployment_state)
    }


# Context Management Endpoints

@app.post("/context/set")
async def set_context(request: ContextRequest):
    """Set a context value."""
    try:
        context_store[request.key] = request.value
        logger.info(f"Context set: {request.key}")
        return {"success": True, "key": request.key}
    except Exception as e:
        logger.error(f"Failed to set context {request.key}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/context/get/{key}")
async def get_context(key: str):
    """Get a context value."""
    try:
        value = context_store.get(key)
        if value is None:
            raise HTTPException(status_code=404, detail=f"Context key '{key}' not found")
        
        return {"key": key, "value": value}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get context {key}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/context/keys")
async def list_context_keys():
    """List all context keys."""
    try:
        keys = list(context_store.keys())
        return {"keys": keys, "count": len(keys)}
    except Exception as e:
        logger.error(f"Failed to list context keys: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/context/delete/{key}")
async def delete_context(key: str):
    """Delete a context key."""
    try:
        if key in context_store:
            del context_store[key]
            logger.info(f"Context deleted: {key}")
            return {"success": True, "key": key}
        else:
            raise HTTPException(status_code=404, detail=f"Context key '{key}' not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete context {key}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/context/clear")
async def clear_context():
    """Clear all context."""
    try:
        context_store.clear()
        logger.info("All context cleared")
        return {"success": True, "message": "All context cleared"}
    except Exception as e:
        logger.error(f"Failed to clear context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Deployment State Management

@app.get("/deployment/state")
async def get_deployment_state():
    """Get current deployment state."""
    try:
        return deployment_state
    except Exception as e:
        logger.error(f"Failed to get deployment state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/deployment/status")
async def update_deployment_status(status: str, details: Dict[str, Any] = {}):
    """Update deployment status."""
    try:
        deployment_state["status"] = status
        deployment_state["details"] = details
        deployment_state["timestamp"] = asyncio.get_event_loop().time()
        
        logger.info(f"Deployment status updated: {status}")
        return {"success": True, "status": status, "details": details}
    except Exception as e:
        logger.error(f"Failed to update deployment status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/deployment/agents")
async def get_agent_status():
    """Get status of all agents."""
    try:
        agent_status = {}
        
        # Check for agent-specific context
        for key, value in context_store.items():
            if key.endswith("_status") or key.endswith("_result"):
                agent_status[key] = value
        
        return {
            "agents": agent_status,
            "total_agents": len(agent_status),
            "deployment_state": deployment_state
        }
    except Exception as e:
        logger.error(f"Failed to get agent status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Utility Endpoints

@app.get("/context/search")
async def search_context(query: str):
    """Search context for keys containing query."""
    try:
        results = {}
        for key, value in context_store.items():
            if query.lower() in key.lower():
                results[key] = value
        
        return {"query": query, "results": results, "count": len(results)}
    except Exception as e:
        logger.error(f"Failed to search context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/context/export")
async def export_context():
    """Export all context as JSON."""
    try:
        return context_store
    except Exception as e:
        logger.error(f"Failed to export context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/context/import")
async def import_context(data: Dict[str, Any]):
    """Import context from JSON."""
    try:
        context_store.update(data)
        logger.info(f"Context imported: {len(data)} keys")
        return {"success": True, "imported_keys": len(data)}
    except Exception as e:
        logger.error(f"Failed to import context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def run_server(host: str = "localhost", port: int = 8080, log_level: str = "info"):
    """Run the MCP server."""
    logger.info(f"Starting MCP Server on {host}:{port}")
    
    uvicorn.run(
        "mcp_server:app",
        host=host,
        port=port,
        log_level=log_level,
        reload=False
    )


if __name__ == "__main__":
    import sys
    
    host = "localhost"
    port = 8080
    log_level = "info"
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            if arg.startswith("--host="):
                host = arg.split("=")[1]
            elif arg.startswith("--port="):
                port = int(arg.split("=")[1])
            elif arg.startswith("--log-level="):
                log_level = arg.split("=")[1]
    
    run_server(host, port, log_level)