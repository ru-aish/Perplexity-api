# VNC-Perplexity MCP Server

This directory contains the Model Context Protocol (MCP) server for the VNC-Perplexity automation system.

## Overview

The MCP server provides a standardized interface to the VNC-Perplexity API, allowing AI agents and other MCP clients to interact with the Perplexity.ai automation system through VNC browser control.

## Features

### Available Tools

1. **vnc_query** - Send queries to Perplexity.ai via VNC automation
   - Parameters: `query` (required), `use_download_mode` (optional), `timeout` (optional)
   - Returns: Processed response from Perplexity.ai

2. **vnc_status** - Get system status
   - Returns: Current status of VNC system, workers, and configuration

3. **vnc_initialize** - Initialize the VNC automation system
   - Returns: Success/failure status of initialization

4. **vnc_cleanup** - Clean up VNC processes and temporary files
   - Returns: Cleanup completion status

5. **vnc_reset** - Reset the VNC environment and workers
   - Returns: Reset completion status

6. **get_latest_response** - Get the latest response from saved files
   - Returns: Most recent processed response

## Installation

1. Install MCP dependencies:
```bash
pip install mcp
```

2. Make the server executable:
```bash
chmod +x server.py
```

## Usage

### Direct Execution
```bash
python server.py
```

### OpenCode Configuration

Add to your `opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "vnc-perplexity": {
      "type": "local",
      "command": ["python", "/path/to/autoEmail/server/mcp/server.py"],
      "enabled": true,
      "environment": {
        "DISPLAY": ":99"
      }
    }
  }
}
```

### Example Tool Usage

```python
# Query Perplexity.ai
result = await client.call_tool("vnc_query", {
    "query": "What is the latest in AI technology?",
    "use_download_mode": True,
    "timeout": 120
})

# Check system status
status = await client.call_tool("vnc_status", {})

# Initialize system
init_result = await client.call_tool("vnc_initialize", {})
```

## Configuration

The MCP server uses the same configuration as the main VNC-Perplexity API:

- **VNC Display**: `:99` (configurable via environment)
- **Download Mode**: Enabled by default
- **Pattern Extraction**: Enabled by default
- **Detection Timeout**: 120 seconds

## Architecture

```
MCP Client (OpenCode/AI Agent)
    ↓ (MCP Protocol)
VNC-Perplexity MCP Server
    ↓ (HTTP API calls)
VNC-Perplexity API Server (:8000)
    ↓ (VNC automation)
VNC Manager → Response Processor
    ↓ (Browser control)
Firefox Browser → Perplexity.ai
```

**Important:** The MCP server works as a proxy that calls the HTTP API endpoints, ensuring it uses the same code path as the working chatbot interface.

## Error Handling

The MCP server includes comprehensive error handling:

- Automatic fallback to saved response files
- Graceful degradation when VNC system is unavailable
- Detailed error messages and logging
- Resource cleanup on shutdown

## Logging

Logs are written to stdout/stderr and include:
- Tool call requests and responses
- VNC system initialization status
- Error conditions and troubleshooting information
- Performance metrics

## Development

### Adding New Tools

1. Add tool definition to `handle_list_tools()`
2. Add handler method (`_handle_new_tool()`)
3. Register handler in `handle_call_tool()`
4. Update documentation

### Testing

Test the MCP server using the MCP development tools:

```bash
# Test tool listing
mcp list-tools

# Test tool execution
mcp call-tool vnc_status
```

## Security Considerations

- The MCP server runs with the same privileges as the VNC system
- Ensure proper isolation when running in production environments
- Monitor resource usage to prevent abuse
- Implement rate limiting if needed for production use

## Troubleshooting

### Common Issues

1. **VNC System Not Available**
   - Check if VNC server is running on display :99
   - Verify Firefox processes are active
   - Run `vnc_initialize` tool

2. **Permission Errors**
   - Ensure script is executable
   - Check file permissions in temp directory
   - Verify environment variables

3. **Timeout Issues**
   - Increase timeout parameter for complex queries
   - Check network connectivity to Perplexity.ai
   - Monitor system resource usage

### Debug Mode

Enable debug logging by setting environment variable:
```bash
export LOG_LEVEL=DEBUG
python server.py
```

## Contributing

When contributing to the MCP server:

1. Follow the existing code patterns
2. Add comprehensive error handling
3. Update documentation
4. Test with various MCP clients
5. Ensure backward compatibility

## Dependencies

- `mcp` >= 0.2.0 - Model Context Protocol implementation
- `asyncio` - Asynchronous I/O support
- VNC-Perplexity core modules (included)

## License

MIT License - See main project license for details.