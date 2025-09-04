#!/bin/bash

# MCP Server Startup Script for VNC-Perplexity
# Usage: ./start_mcp_server.sh

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Starting VNC-Perplexity MCP Server${NC}"
echo "========================================="

# Check if MCP is installed
if ! python -c "import mcp" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  MCP not found, installing...${NC}"
    pip install mcp
fi

# Check if httpx is installed
if ! python -c "import httpx" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  httpx not found, installing...${NC}"
    pip install httpx
fi

# Check if main API server is running
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${RED}❌ VNC-Perplexity API server not running at http://localhost:8000${NC}"
    echo "Please start the main server first:"
    echo "  cd .. && ./start_server.sh"
    echo ""
    exit 1
fi

# Set environment variables
export DISPLAY=:99
export PYTHONPATH="${SCRIPT_DIR}/..:${PYTHONPATH}"

echo -e "${GREEN}📡 Starting MCP Server...${NC}"
echo "Environment: DISPLAY=$DISPLAY"
echo "Working Directory: $SCRIPT_DIR"
echo ""

# Start the MCP server
python server.py