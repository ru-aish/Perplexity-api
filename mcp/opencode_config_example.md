# Example OpenCode Configuration for VNC-Perplexity MCP

Add this configuration to your `opencode.json` file to enable the VNC-Perplexity MCP server:

## Basic Configuration

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "vnc-perplexity": {
      "type": "local",
      "command": ["python", "/home/rudra/Code/autoEmail/server/mcp/server.py"],
      "enabled": true,
      "environment": {
        "DISPLAY": ":99",
        "PYTHONPATH": "/home/rudra/Code/autoEmail/server"
      }
    }
  }
}
```

## Advanced Configuration with Multiple Tools

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "vnc-perplexity": {
      "type": "local",
      "command": ["python", "/home/rudra/Code/autoEmail/server/mcp/server.py"],
      "enabled": true,
      "environment": {
        "DISPLAY": ":99",
        "PYTHONPATH": "/home/rudra/Code/autoEmail/server",
        "LOG_LEVEL": "INFO"
      }
    }
  },
  "tools": {
    "vnc_perplexity*": true
  }
}
```

## Per-Agent Configuration

If you want to use VNC-Perplexity tools only for specific agents:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "vnc-perplexity": {
      "type": "local", 
      "command": ["python", "/home/rudra/Code/autoEmail/server/mcp/server.py"],
      "enabled": true,
      "environment": {
        "DISPLAY": ":99"
      }
    }
  },
  "tools": {
    "vnc_perplexity*": false
  },
  "agent": {
    "research-agent": {
      "tools": {
        "vnc_perplexity*": true
      }
    },
    "ai-assistant": {
      "tools": {
        "vnc_query": true,
        "get_latest_response": true
      }
    }
  }
}
```

## Development Configuration

For development with debug logging:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "vnc-perplexity-dev": {
      "type": "local",
      "command": ["python", "/home/rudra/Code/autoEmail/server/mcp/server.py"],
      "enabled": true,
      "environment": {
        "DISPLAY": ":99",
        "LOG_LEVEL": "DEBUG",
        "PYTHONPATH": "/home/rudra/Code/autoEmail/server"
      }
    }
  }
}
```

## Usage Examples

Once configured, you can use the tools in OpenCode:

### Basic Query
```
Ask Perplexity about the latest AI developments using vnc_query tool
```

### Check System Status
```
Check the VNC system status using vnc_status tool
```

### Initialize System
```
Initialize the VNC automation system using vnc_initialize tool
```

### Get Latest Response
```
Get the most recent response using get_latest_response tool
```

## Troubleshooting Configuration

### Path Issues
Make sure the path to server.py is absolute:
```json
"command": ["python", "/full/path/to/autoEmail/server/mcp/server.py"]
```

### Environment Variables
Ensure proper environment setup:
```json
"environment": {
  "DISPLAY": ":99",
  "PYTHONPATH": "/home/rudra/Code/autoEmail/server",
  "PATH": "/usr/bin:/bin:/usr/local/bin"
}
```

### Permission Issues
Make sure scripts are executable:
```bash
chmod +x /home/rudra/Code/autoEmail/server/mcp/server.py
chmod +x /home/rudra/Code/autoEmail/server/mcp/start_mcp_server.sh
```