#!/bin/bash

echo "🚀 Starting VNC-Perplexity API Server"
echo "======================================"

# Change to server directory
cd "$(dirname "$0")"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Make scripts executable
chmod +x scripts/*.sh

# Create necessary directories
mkdir -p temp logs

echo ""
echo "✅ Setup complete!"
echo ""
echo "🔧 Available commands:"
echo "  - Start server: python main.py"
echo "  - Run tests: python -m pytest tests/ -v"
echo "  - Health check: curl http://localhost:8000/health"
echo ""
echo "📖 API Endpoints:"
echo "  - OpenAI: POST http://localhost:8000/v1/chat/completions"
echo "  - Anthropic: POST http://localhost:8000/v1/messages"
echo "  - Models: GET http://localhost:8000/v1/models"
echo "  - Status: GET http://localhost:8000/status"
echo ""

# Ask if user wants to start the server
read -p "🚀 Start the server now? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🚀 Starting server on http://0.0.0.0:8000"
    python main.py
fi