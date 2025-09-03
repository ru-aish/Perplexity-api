# VNC-Perplexity API Server

A production-ready OpenAI/Anthropic compatible API server that uses VNC browser automation with Perplexity.ai to provide intelligent responses through a sliding window architecture.

## Features

🚀 **OpenAI & Anthropic Compatible APIs**
- `/v1/chat/completions` - OpenAI chat completions
- `/v1/messages` - Anthropic messages 
- `/v1/models` - Model listings
- Full request/response compatibility

🖥️ **VNC Browser Automation**
- Automated VNC environment setup
- 5 concurrent Perplexity workers
- Intelligent worker pool management
- Fault tolerance and recovery

🔄 **Sliding Window Response System**
- Intelligent response comparison
- Memory-efficient storage
- Automatic cleanup of old responses
- Quality-based response selection

⚡ **Production Ready**
- Async/await throughout
- Comprehensive error handling
- Request/response logging
- Health monitoring endpoints

## Quick Start

### 1. Installation

```bash
# Clone and setup
cd server/
pip install -r requirements.txt

# Make scripts executable
chmod +x scripts/*.sh
```

### 2. Start the Server

```bash
# Start the API server
python main.py

# Or with uvicorn directly
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Test the API

```bash
# Health check
curl http://localhost:8000/health

# OpenAI compatible request
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "perplexity-pro",
    "messages": [{"role": "user", "content": "What is artificial intelligence?"}],
    "temperature": 0.7
  }'

# Anthropic compatible request  
curl -X POST http://localhost:8000/v1/messages \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-3-sonnet", 
    "max_tokens": 1000,
    "messages": [{"role": "user", "content": "Explain quantum computing"}]
  }'
```

## Architecture

### Components

- **FastAPI Server** (`main.py`) - API endpoints and request routing
- **VNC Manager** (`core/vnc_manager.py`) - Browser automation control
- **Response Processor** (`core/response_processor.py`) - Sliding window logic
- **API Models** (`core/api_models.py`) - Request/response validation
- **Configuration** (`core/config.py`) - Environment management

### VNC Scripts

- `starter.sh` - Initialize VNC server on display :99
- `opner.sh` - Setup 5 Perplexity browser tabs 
- `worker_prompter_v2.sh` - Send prompts to workers
- `saver_proper.sh` - Extract responses from workers

### Sliding Window Logic

1. **First Request**: Save response as `current_response.md`
2. **Subsequent Requests**: 
   - Load previous response
   - Generate new response
   - Compare quality (length, completeness, structure)
   - Keep better response, delete worse
   - Slide window forward

## Configuration

Environment variables (prefix `PERPLEXITY_API_`):

```bash
export PERPLEXITY_API_HOST="0.0.0.0"
export PERPLEXITY_API_PORT="8000"
export PERPLEXITY_API_DEBUG="false"
export PERPLEXITY_API_MAX_WORKERS="5"
export PERPLEXITY_API_WORKER_TIMEOUT="120"
```

Or use `.env` file:

```bash
PERPLEXITY_API_HOST=0.0.0.0
PERPLEXITY_API_PORT=8000
PERPLEXITY_API_DEBUG=false
```

## API Endpoints

### OpenAI Compatible

#### POST /v1/chat/completions
```json
{
  "model": "perplexity-pro",
  "messages": [
    {"role": "user", "content": "Your question here"}
  ],
  "temperature": 0.7,
  "max_tokens": 1000
}
```

#### GET /v1/models
Returns list of available models.

### Anthropic Compatible  

#### POST /v1/messages
```json
{
  "model": "claude-3-sonnet",
  "max_tokens": 1000, 
  "messages": [
    {"role": "user", "content": "Your question here"}
  ]
}
```

### Management Endpoints

#### GET /health
System health check with VNC status.

#### GET /status  
Detailed server and worker status.

#### POST /reset
Reset VNC environment and workers.

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest

# Run with coverage
pytest --cov=core --cov-report=html

# Run specific test file
pytest tests/test_api.py -v
```

### Project Structure

```
server/
├── main.py                    # FastAPI application
├── core/                     # Core modules
│   ├── __init__.py
│   ├── config.py            # Configuration management
│   ├── api_models.py        # Pydantic models  
│   ├── vnc_manager.py       # VNC automation
│   └── response_processor.py # Sliding window logic
├── scripts/                 # VNC automation scripts
│   ├── starter.sh          # VNC initialization
│   ├── opner.sh            # Browser setup
│   ├── worker_prompter_v2.sh # Prompt sending
│   └── saver_proper.sh     # Response extraction
├── tests/                  # Test suite
│   ├── test_api.py        # API testing
│   ├── test_vnc.py        # VNC testing
│   ├── test_integration.py # E2E testing
│   └── conftest.py        # Test fixtures
├── temp/                  # Response storage (auto-created)
├── logs/                  # Log files (auto-created)
├── requirements.txt       # Dependencies
├── README.md             # This file
└── .gitignore           # Git ignore rules
```

## Deployment

### Docker (Recommended)

```dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    xvfb firefox-esr xdotool autocutsel \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Systemd Service

```ini
[Unit]
Description=VNC-Perplexity API Server
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/perplexity-api
ExecStart=/opt/perplexity-api/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

### VNC Issues

```bash
# Check VNC server
ps aux | grep Xvnc

# Test VNC connection
vncviewer localhost:5999

# Check display
echo $DISPLAY  # Should be :99
```

### Worker Issues

```bash
# Check Firefox processes
ps aux | grep firefox

# View worker status
curl http://localhost:8000/status

# Reset environment  
curl -X POST http://localhost:8000/reset
```

### Debugging

```bash
# Enable debug mode
export PERPLEXITY_API_DEBUG=true

# View logs
tail -f logs/server.log
tail -f logs/vnc_automation.log
```

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Create an issue on GitHub
- Check logs in `logs/` directory
- Use debug mode for detailed logging