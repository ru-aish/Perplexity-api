#!/usr/bin/env python3
"""
Test script to verify MCP server functionality
"""

import asyncio
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Test the HTTP client approach directly
import httpx

async def test_mcp_query():
    """Test the MCP server query functionality"""
    print("🧪 Testing MCP Server Query Functionality")
    print("=" * 50)
    
    api_base_url = "http://localhost:8000"
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            # Test 1: Health check
            print("\n1. Testing API server health...")
            response = await client.get(f"{api_base_url}/health")
            if response.status_code == 200:
                print("✅ API server is healthy")
                data = response.json()
                print(f"   VNC Running: {data.get('vnc_running', False)}")
                print(f"   Workers Active: {data.get('workers_active', 0)}")
            else:
                print("❌ API server health check failed")
                return
            
            # Test 2: Status check
            print("\n2. Testing API server status...")
            response = await client.get(f"{api_base_url}/status")
            if response.status_code == 200:
                print("✅ API server status retrieved")
                data = response.json()
                print(f"   Uptime: {data.get('uptime_seconds', 0)} seconds")
                print(f"   Requests Processed: {data.get('requests_processed', 0)}")
            else:
                print("❌ API server status check failed")
            
            # Test 3: Simple query (like MCP would do)
            print("\n3. Testing simple query (same as MCP server)...")
            payload = {
                "model": "perplexity-pro",
                "messages": [{"role": "user", "content": "What is 2+2?"}],
                "temperature": 0.7,
                "max_tokens": 100
            }
            
            print("   Sending query...")
            response = await client.post(
                f"{api_base_url}/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=120
            )
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                print("✅ Query successful!")
                print(f"   Response: {content[:100]}...")
            else:
                print(f"❌ Query failed: {response.status_code}")
                if response.headers.get("content-type") == "application/json":
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                else:
                    print(f"   Error: {response.text}")
            
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")

if __name__ == "__main__":
    asyncio.run(test_mcp_query())