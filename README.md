# VNC-Perplexity API Server

🤖 **OpenAI & Anthropic Compatible API Server using VNC Browser Automation with Perplexity.ai**

A FastAPI server that provides OpenAI and Anthropic compatible endpoints by automating Perplexity.ai through VNC (Virtual Network Computing). This allows you to integrate Perplexity's powerful AI search capabilities into your applications using familiar API formats.

## 🌟 Features

- **OpenAI Compatible API** - `/v1/chat/completions` endpoint
- **Anthropic Compatible API** - `/v1/messages` endpoint  
- **VNC Browser Automation** - Automated Firefox browser control
- **Multi-Worker Support** - Concurrent request processing (up to 5 workers)
- **Multiple Response Modes** - Clipboard and download-based extraction
- **Pattern Extraction** - Clean, formatted responses
- **Health Monitoring** - Comprehensive status endpoints
- **Terminal Interface** - Interactive chatbot for testing
- **Docker Support** - Containerized deployment ready
- **Comprehensive Logging** - Detailed operation logs

## 📋 Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Quick Start](#quick-start)
- [API Usage](#api-usage)
- [Terminal Chatbot](#terminal-chatbot)
- [API Documentation](#api-documentation)
- [Architecture](#architecture)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## 🔧 Requirements

### System Requirements

- **Operating System**: Linux (Ubuntu 20.04+ recommended)
- **Python**: 3.9 or higher
- **Memory**: 2GB RAM minimum, 4GB recommended
- **Storage**: 1GB free space minimum
- **Network**: Internet connection for Perplexity.ai access

### Dependencies

#### System Packages
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    xvfb \
    x11vnc \
    firefox \
    xdotool \
    openbox \
    autocutsel \
    curl \
    wget
```

#### Python Packages
See [requirements.txt](requirements.txt) for the complete list:
- `fastapi>=0.100.0` - Web framework
- `uvicorn[standard]>=0.20.0` - ASGI server
- `pydantic>=2.0.0` - Data validation
- `httpx>=0.24.0` - HTTP client
- `aiofiles>=22.1.0` - Async file operations
- `pyperclip>=1.8.0` - Clipboard operations
- `psutil>=5.9.0` - System monitoring

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/ru-aish/Perplexity-api.git
cd Perplexity-api
```

### 2. Quick Setup (Recommended)
```bash
# Make the startup script executable
chmod +x start_server.sh

# Run the setup and start script
./start_server.sh
```

The startup script will:
- Create a Python virtual environment
- Install all dependencies
- Set up necessary directories
- Clean up any existing processes
- Optionally start the server

### 3. Manual Setup

#### Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

#### Install Dependencies
```bash
pip install -r requirements.txt
```

#### Setup Environment
```bash
# Copy environment template
cp .env.example .env

# Edit configuration (optional)
nano .env

# Create necessary directories
mkdir -p temp logs
```

#### Make Scripts Executable
```bash
chmod +x scripts/*.sh
```

## ⚙️ Configuration

### Environment Variables

Copy `.env.example` to `.env` and customize as needed:

```bash
# Server settings
PERPLEXITY_API_HOST=0.0.0.0
PERPLEXITY_API_PORT=8000
PERPLEXITY_API_DEBUG=false

# VNC settings
PERPLEXITY_API_DISPLAY=:99
PERPLEXITY_API_VNC_PORT=1001
PERPLEXITY_API_VNC_GEOMETRY=1920x1080

# Processing modes
PERPLEXITY_API_USE_DOWNLOAD_MODE=true
PERPLEXITY_API_USE_PATTERN_EXTRACTION=true

# Worker settings
PERPLEXITY_API_MAX_WORKERS=5
PERPLEXITY_API_WORKER_TIMEOUT=120

# Response processing
PERPLEXITY_API_MAX_RESPONSE_SIZE=1000000
PERPLEXITY_API_CLEANUP_INTERVAL=3600
```

### Configuration Options Explained

| Variable | Default | Description |
|----------|---------|-------------|
| `PERPLEXITY_API_HOST` | `0.0.0.0` | Server bind address |
| `PERPLEXITY_API_PORT` | `8000` | Server port |
| `PERPLEXITY_API_USE_DOWNLOAD_MODE` | `true` | Use download method for responses |
| `PERPLEXITY_API_USE_PATTERN_EXTRACTION` | `true` | Extract clean answers from responses |
| `PERPLEXITY_API_MAX_WORKERS` | `5` | Maximum concurrent workers |
| `PERPLEXITY_API_WORKER_TIMEOUT` | `120` | Worker timeout in seconds |
| `PERPLEXITY_API_VNC_GEOMETRY` | `1920x1080` | VNC display resolution |

## 🎯 Quick Start

### 1. Start the Server
```bash
# Using the startup script (recommended)
./start_server.sh

# Or manually
source venv/bin/activate
python main.py
```

The server will start on `http://localhost:8000`

### 2. Health Check
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00",
  "vnc_running": true,
  "workers_active": 5,
  "uptime_seconds": 60
}
```

### 3. Test the API
```bash
# OpenAI format
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "perplexity-pro",
    "messages": [
      {"role": "user", "content": "What is quantum computing?"}
    ]
  }'

# Anthropic format  
curl -X POST http://localhost:8000/v1/messages \
  -H "Content-Type: application/json" \
  -d '{
    "model": "perplexity-fast",
    "max_tokens": 1000,
    "messages": [
      {"role": "user", "content": "Explain machine learning"}
    ]
  }'
```

## 📱 API Usage

### OpenAI Chat Completions

**Endpoint**: `POST /v1/chat/completions`

**Request Format**:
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

**Response Format**:
```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1699999999,
  "model": "perplexity-pro",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Response from Perplexity..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 50,
    "total_tokens": 60
  }
}
```

### Anthropic Messages

**Endpoint**: `POST /v1/messages`

**Request Format**:
```json
{
  "model": "perplexity-fast",
  "max_tokens": 1000,
  "messages": [
    {"role": "user", "content": "Your question here"}
  ]
}
```

**Response Format**:
```json
{
  "id": "msg_abc123",
  "type": "message",
  "role": "assistant",
  "content": [
    {"type": "text", "text": "Response from Perplexity..."}
  ],
  "model": "perplexity-fast",
  "stop_reason": "end_turn",
  "usage": {
    "input_tokens": 10,
    "output_tokens": 50
  }
}
```

### Available Models

**Endpoint**: `GET /v1/models`

```json
{
  "object": "list",
  "data": [
    {
      "id": "perplexity-pro",
      "object": "model",
      "created": 1699999999,
      "owned_by": "perplexity"
    },
    {
      "id": "perplexity-fast", 
      "object": "model",
      "created": 1699999999,
      "owned_by": "perplexity"
    }
  ]
}
```

## 💬 Terminal Chatbot

Interactive terminal interface for testing the API:

### Start the Chatbot
```bash
# Basic usage
python terminal_chatbot.py

# With custom server URL
python terminal_chatbot.py --url http://localhost:8000

# With specific model and mode
python terminal_chatbot.py --model perplexity-pro --mode openai
```

### Available Commands
- `help` - Show all commands
- `status` - Check server status
- `health` - Quick health check  
- `models` - List available models
- `history` - Show conversation history
- `clear` - Clear conversation history
- `model <name>` - Change current model
- `mode <openai|anthropic>` - Change API mode
- `config` - Show current configuration
- `exit` or `quit` - Exit the chatbot

### Example Session
```
🤖 VNC-Perplexity API Terminal Chatbot
[openai:perplexity-pro] 💬 What is artificial intelligence?

🔍 Searching with Perplexity...

🤖 Response
Artificial intelligence (AI) refers to the simulation of human intelligence 
in machines that are programmed to think like humans and mimic their actions...

[openai:perplexity-pro] 💬 help
```

## 📚 API Documentation

### Endpoints Overview

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Root endpoint with API information |
| `/health` | GET | Health check |
| `/status` | GET | Detailed server status |
| `/v1/models` | GET | List available models |
| `/v1/chat/completions` | POST | OpenAI chat completions |
| `/v1/messages` | POST | Anthropic messages |
| `/docs` | GET | Interactive API documentation (Swagger) |

### Status Endpoint

**Endpoint**: `GET /status`

**Response**:
```json
{
  "server_time": "2024-01-01T12:00:00",
  "uptime_seconds": 3600,
  "requests_processed": 42,
  "vnc": {
    "vnc_running": true,
    "active_workers": 5,
    "display": ":99",
    "geometry": "1920x1080"
  },
  "response_processor": {
    "responses_stored": 3,
    "last_cleanup": "2024-01-01T11:00:00"
  }
}
```

### Error Handling

All endpoints return structured error responses:

```json
{
  "error": "Error description",
  "detail": "Detailed error information",
  "code": "error_code"
}
```

Common HTTP status codes:
- `200` - Success
- `400` - Bad Request (invalid input)
- `500` - Internal Server Error
- `503` - Service Unavailable (VNC not ready)

## 🏗️ Architecture

### Components Overview

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   FastAPI       │    │ VNC Manager  │    │   Firefox       │
│   Server        │───▶│              │───▶│   Browsers      │
│                 │    │              │    │   (Workers)     │
└─────────────────┘    └──────────────┘    └─────────────────┘
         │                       │                    │
         ▼                       ▼                    ▼
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│  API Models     │    │  Response    │    │  Perplexity.ai  │
│  (OpenAI/       │    │  Processor   │    │  Website        │
│   Anthropic)    │    │              │    │                 │
└─────────────────┘    └──────────────┘    └─────────────────┘
```

### VNC Automation Flow

1. **Request Reception**: FastAPI receives API request
2. **VNC Initialization**: VNC manager ensures display is ready
3. **Worker Assignment**: Request assigned to available worker
4. **Browser Automation**: Script opens Perplexity tab and sends query
5. **Response Detection**: Monitor for response completion
6. **Content Extraction**: Extract response via download or clipboard
7. **Response Processing**: Clean and format the response
8. **API Response**: Return formatted response to client

### Directory Structure

```
Perplexity-api/
├── main.py                 # FastAPI server entry point
├── terminal_chatbot.py     # Interactive terminal interface
├── start_server.sh         # Server startup script
├── requirements.txt        # Python dependencies
├── setup.py               # Package configuration
├── .env.example           # Environment template
├── .gitignore            # Git ignore rules
├── core/                 # Core application modules
│   ├── __init__.py
│   ├── config.py         # Configuration management
│   ├── vnc_manager.py    # VNC automation manager
│   ├── response_processor.py # Response processing
│   ├── api_models.py     # Pydantic models
│   ├── vnc_response_detector.py # Response detection
│   └── content_differ.py # Content comparison
├── scripts/              # VNC automation scripts
│   ├── starter.sh        # VNC environment setup
│   ├── opner.sh         # Browser initialization
│   ├── worker_prompter_v2.sh # Prompt sending
│   ├── saver_proper.sh  # Response extraction
│   ├── download.sh      # Download mode script
│   └── README.md        # Scripts documentation
├── logs/                # Application logs
├── temp/                # Temporary files
└── README.md            # This file
```

## 🔧 Troubleshooting

### Common Issues

#### 1. VNC Server Not Starting
```bash
# Check if display is already in use
ps aux | grep Xvfb

# Kill existing processes
pkill -f "Xvfb.*:99"
pkill -f "x11vnc.*:99"

# Restart server
./start_server.sh
```

#### 2. Firefox Not Opening
```bash
# Check if Firefox is installed
firefox --version

# Install if missing (Ubuntu/Debian)
sudo apt install firefox

# Check VNC environment
echo $DISPLAY
```

#### 3. Workers Not Responding
```bash
# Check worker status
curl http://localhost:8000/status

# Restart VNC environment
pkill firefox
python main.py
```

#### 4. Permission Errors
```bash
# Make scripts executable
chmod +x scripts/*.sh
chmod +x start_server.sh

# Check file permissions
ls -la scripts/
```

#### 5. Dependencies Missing
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Update system packages
sudo apt update && sudo apt upgrade
```

### Debug Mode

Enable debug logging by setting environment variable:
```bash
export PERPLEXITY_API_DEBUG=true
export PERPLEXITY_API_LOG_LEVEL=DEBUG
python main.py
```

### Log Files

Check log files for detailed information:
```bash
# Server logs
tail -f logs/server_*.log

# VNC automation logs
tail -f temp/*.log
```

### Performance Tuning

#### For High Traffic
```bash
# Increase worker count
export PERPLEXITY_API_MAX_WORKERS=10

# Increase timeouts
export PERPLEXITY_API_WORKER_TIMEOUT=180
export PERPLEXITY_API_COLOR_DETECTION_TIMEOUT=150
```

#### For Low Resources
```bash
# Reduce workers
export PERPLEXITY_API_MAX_WORKERS=2

# Use smaller VNC resolution
export PERPLEXITY_API_VNC_GEOMETRY=1280x720
```

### Health Checks

Regular health monitoring:
```bash
# Basic health check
curl -f http://localhost:8000/health || echo "Server unhealthy"

# Detailed status
curl -s http://localhost:8000/status | jq .
```

## 🤝 Contributing

We welcome contributions! Please see our contributing guidelines:

### Development Setup

1. **Fork the repository**
2. **Clone your fork**
   ```bash
   git clone https://github.com/your-username/Perplexity-api.git
   cd Perplexity-api
   ```

3. **Create development environment**
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install -e .
   ```

4. **Run tests**
   ```bash
   python -m pytest tests/ -v
   ```

### Coding Standards

- Follow PEP 8 style guidelines
- Use type hints where possible
- Add docstrings to functions and classes
- Write tests for new functionality
- Update documentation as needed

### Submitting Changes

1. Create a feature branch
2. Make your changes
3. Add tests if applicable
4. Update documentation
5. Submit a pull request

### Reporting Issues

When reporting issues, please include:
- Operating system and version
- Python version
- Error messages and logs
- Steps to reproduce
- Expected vs actual behavior

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Perplexity.ai** - For providing the AI search capabilities
- **FastAPI** - For the excellent web framework
- **VNC Community** - For the remote desktop technology
- **Contributors** - For making this project better

## 📞 Support

- **Documentation**: Check this README and `/docs` endpoint
- **Issues**: Report bugs via GitHub Issues
- **Discussions**: Use GitHub Discussions for questions
- **Terminal Chatbot**: Use `python terminal_chatbot.py` for testing

---

**Happy Coding!** 🚀

*If you find this project useful, please consider giving it a star ⭐*