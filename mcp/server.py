#!/usr/bin/env python3
"""
MCP Server for VNC-Perplexity API
Provides Model Context Protocol interface to the VNC-Perplexity automation system
"""

import asyncio
import json
import logging
import sys
from typing import Any, Dict, List, Optional, Sequence
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    TextContent,
    Tool,
)

# HTTP client for calling API
import httpx

# Import our VNC-Perplexity components for status only
from core.config import config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class VNCPerplexityMCPServer:
    """MCP Server for VNC-Perplexity automation"""
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.server = Server("vnc-perplexity")
        self.api_base_url = api_base_url.rstrip('/')
        self.http_client = httpx.AsyncClient(timeout=300.0)  # 5 minute timeout
        
        # Register handlers
        self._register_handlers()
    
    def _register_handlers(self):
        """Register MCP server handlers"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available tools"""
            return [
                Tool(
                    name="vnc_query",
                    description="Send a query to Perplexity.ai via VNC automation and get response",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The query to send to Perplexity.ai"
                            },
                            "use_download_mode": {
                                "type": "boolean",
                                "description": "Whether to use download mode with color detection (default: true)",
                                "default": True
                            },
                            "timeout": {
                                "type": "integer",
                                "description": "Timeout in seconds for the query (default: 120)",
                                "default": 120
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="vnc_status",
                    description="Get the status of the VNC automation system",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="vnc_initialize",
                    description="Initialize the VNC automation system",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="vnc_cleanup",
                    description="Clean up VNC processes and temporary files",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="vnc_reset",
                    description="Reset the VNC environment and workers",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="get_latest_response",
                    description="Get the latest response from saved MD files",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
            """Handle tool calls"""
            
            try:
                if name == "vnc_query":
                    return await self._handle_vnc_query(arguments)
                elif name == "vnc_status":
                    return await self._handle_vnc_status(arguments)
                elif name == "vnc_initialize":
                    return await self._handle_vnc_initialize(arguments)
                elif name == "vnc_cleanup":
                    return await self._handle_vnc_cleanup(arguments)
                elif name == "vnc_reset":
                    return await self._handle_vnc_reset(arguments)
                elif name == "get_latest_response":
                    return await self._handle_get_latest_response(arguments)
                else:
                    return [TextContent(
                        type="text",
                        text=f"Error: Unknown tool '{name}'"
                    )]
                    
            except Exception as e:
                logger.error(f"Error handling tool call '{name}': {e}")
                return [TextContent(
                    type="text",
                    text=f"Error: {str(e)}"
                )]
    
    async def _ensure_initialized(self) -> bool:
        """Check if API server is accessible"""
        try:
            response = await self.http_client.get(f"{self.api_base_url}/health")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"❌ API server not accessible: {e}")
            return False
    
    async def _handle_vnc_query(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle VNC query tool call by calling HTTP API"""
        query = arguments.get("query", "")
        use_download_mode = arguments.get("use_download_mode", True)
        timeout = arguments.get("timeout", 120)
        
        if not query:
            return [TextContent(
                type="text",
                text="Error: Query parameter is required"
            )]
        
        # Ensure API server is accessible
        if not await self._ensure_initialized():
            return [TextContent(
                type="text",
                text="Error: API server is not accessible. Make sure the VNC-Perplexity server is running."
            )]
        
        try:
            logger.info(f"🔍 Processing query via HTTP API: {query[:100]}...")
            
            # Call the HTTP API (same as chatbot does)
            payload = {
                "model": "perplexity-pro",
                "messages": [{"role": "user", "content": query}],
                "temperature": 0.7,
                "max_tokens": 2000
            }
            
            # Use longer timeout for this specific request
            response = await self.http_client.post(
                f"{self.api_base_url}/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                
                return [TextContent(
                    type="text",
                    text=content
                )]
            else:
                error_data = response.json() if response.headers.get("content-type") == "application/json" else {"error": response.text}
                error_msg = f"API Error ({response.status_code}): {error_data.get('error', 'Unknown error')}"
                logger.error(error_msg)
                return [TextContent(
                    type="text",
                    text=f"Error: {error_msg}"
                )]
                    
        except Exception as e:
            logger.error(f"❌ Error processing query: {e}")
            return [TextContent(
                type="text",
                text=f"Error: {str(e)}"
            )]
    
    async def _handle_vnc_status(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle VNC status tool call via HTTP API"""
        try:
            response = await self.http_client.get(f"{self.api_base_url}/status")
            
            if response.status_code == 200:
                data = response.json()
                return [TextContent(
                    type="text",
                    text=json.dumps(data, indent=2)
                )]
            else:
                return [TextContent(
                    type="text",
                    text=f"Error: Failed to get status ({response.status_code})"
                )]
            
        except Exception as e:
            logger.error(f"❌ Error getting status: {e}")
            return [TextContent(
                type="text",
                text=f"Error: {str(e)}"
            )]
    
    async def _handle_vnc_initialize(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle VNC initialization tool call via health check"""
        try:
            if await self._ensure_initialized():
                return [TextContent(
                    type="text",
                    text="✅ VNC API server is accessible and running"
                )]
            else:
                return [TextContent(
                    type="text",
                    text="❌ VNC API server is not accessible. Please start the server first."
                )]
                
        except Exception as e:
            logger.error(f"❌ Error checking initialization: {e}")
            return [TextContent(
                type="text",
                text=f"Error: {str(e)}"
            )]
    
    async def _handle_vnc_cleanup(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle VNC cleanup tool call - info only since we use HTTP API"""
        return [TextContent(
            type="text",
            text="ℹ️ MCP server uses HTTP API. Use the main server management tools for cleanup operations."
        )]
    
    async def _handle_vnc_reset(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle VNC reset tool call - info only since we use HTTP API"""
        return [TextContent(
            type="text",
            text="ℹ️ MCP server uses HTTP API. Use the main server management tools for reset operations."
        )]
    
    async def _handle_get_latest_response(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle get latest response tool call"""
        try:
            # Try to get health status which might include recent activity info
            response = await self.http_client.get(f"{self.api_base_url}/health")
            
            if response.status_code == 200:
                return [TextContent(
                    type="text",
                    text="ℹ️ To get latest responses, use vnc_query tool or check the main server logs/temp files."
                )]
            else:
                return [TextContent(
                    type="text",
                    text="❌ API server not accessible for latest response check"
                )]
                
        except Exception as e:
            logger.error(f"❌ Error checking for latest response: {e}")
            return [TextContent(
                type="text",
                text=f"Error: {str(e)}"
            )]
    
    async def run(self, transport_type: str = "stdio"):
        """Run the MCP server"""
        logger.info("🚀 Starting VNC-Perplexity MCP Server...")
        
        if transport_type == "stdio":
            # Use stdio transport (default for MCP)
            from mcp.server.stdio import stdio_server
            
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    InitializationOptions(
                        server_name="vnc-perplexity",
                        server_version="1.0.0",
                        capabilities=self.server.get_capabilities(
                            notification_options=NotificationOptions(),
                            experimental_capabilities={}
                        ),
                    ),
                )
        else:
            raise ValueError(f"Unsupported transport type: {transport_type}")


async def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="VNC-Perplexity MCP Server")
    parser.add_argument("--api-url", default="http://localhost:8000", help="VNC-Perplexity API server URL")
    
    args = parser.parse_args()
    
    server = VNCPerplexityMCPServer(api_base_url=args.api_url)
    
    # Handle graceful shutdown
    import signal
    
    def signal_handler(signum, frame):
        logger.info("🛑 Received shutdown signal")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await server.run()
    except KeyboardInterrupt:
        logger.info("🛑 Server interrupted by user")
    except Exception as e:
        logger.error(f"❌ Server error: {e}")
    finally:
        # Close HTTP client
        await server.http_client.aclose()
        logger.info("✅ Server shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())