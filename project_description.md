# VNC-Perplexity API Server

## Project Overview

This project provides a production-ready API server that bridges OpenAI and Anthropic compatible endpoints with VNC browser automation and Perplexity.ai intelligence. The system uses a novel sliding window approach for response management, ensuring optimal response quality while maintaining memory efficiency.

## Core Innovation: Sliding Window Response Architecture

The server implements an intelligent sliding window system that:

1. **Maintains Context**: Keeps the most recent high-quality response
2. **Compares Quality**: Evaluates new responses against previous ones
3. **Optimizes Storage**: Automatically cleans up inferior responses
4. **Ensures Continuity**: Provides consistent, improving responses over time

## Technical Architecture

### VNC Automation Pipeline
- **Display Management**: Headless VNC server on `:99` with 1920x1080 resolution
- **Browser Orchestration**: 5 concurrent Firefox tabs with Perplexity.ai workers
- **Worker Pool**: Round-robin assignment with fault tolerance
- **Response Extraction**: Clipboard-based content capture with search positioning

### API Compatibility Layer
- **OpenAI Endpoints**: Complete `/v1/chat/completions` and `/v1/models` support
- **Anthropic Endpoints**: Full `/v1/messages` compatibility with Claude-style requests
- **Request Validation**: Pydantic models ensure proper request structure
- **Response Formatting**: Automatic conversion to expected API formats

### Response Processing Engine
- **Content Cleaning**: Removes Perplexity UI artifacts and navigation elements
- **Quality Assessment**: Evaluates responses based on length, structure, and completeness
- **Intelligent Comparison**: Selects superior responses using multiple criteria
- **Async Operations**: Non-blocking file I/O and processing

## Use Cases

### AI Application Development
Replace OpenAI or Anthropic API calls with this server for:
- Enhanced research capabilities through Perplexity's search integration
- Cost-effective alternative to premium AI APIs
- Hybrid AI workflows combining search and generation

### Enterprise Integration
- **Drop-in Replacement**: Minimal code changes for existing applications
- **Private Deployment**: Run entirely on internal infrastructure
- **Custom Scaling**: Adjust worker count based on load requirements

### Research and Development
- **Response Analysis**: Study response quality variations over time
- **Automation Testing**: Reliable platform for testing AI integrations
- **Performance Optimization**: Benchmark different prompt strategies

## Performance Characteristics

- **Latency**: 10-30 seconds per request (Perplexity processing time)
- **Throughput**: Up to 5 concurrent requests (worker pool limit)
- **Memory Usage**: Optimized through sliding window cleanup
- **Reliability**: Automatic error recovery and worker restart capabilities

## Security Features

- **Isolated Environment**: VNC containerization prevents system interference
- **Request Validation**: Comprehensive input sanitization
- **Error Isolation**: Worker failures don't affect other operations
- **Resource Limits**: Configurable timeouts and memory constraints

## Deployment Options

### Development Environment
Single-machine deployment with local VNC display for testing and development.

### Production Environment  
Headless deployment with multiple worker nodes for high availability.

### Container Deployment
Docker-based deployment with orchestration support for scaling.

## Future Enhancements

### Planned Features
- **Multi-Model Support**: Integration with additional AI services
- **Response Caching**: Intelligent caching based on prompt similarity
- **Load Balancing**: Automatic distribution across multiple server instances
- **Analytics Dashboard**: Real-time monitoring and performance metrics

### Extension Points
- **Custom Processors**: Plugin architecture for response processing
- **Authentication**: OAuth and API key management
- **Rate Limiting**: Configurable request throttling
- **Webhook Support**: Event-driven integrations

## Technical Requirements

### System Dependencies
- Linux environment with X11 support
- Python 3.9+ with asyncio capabilities
- VNC server (Xvnc) and window manager (Openbox)
- Firefox browser with automation tools (xdotool)

### Network Requirements
- Internet access for Perplexity.ai
- Port 8000 for API server (configurable)
- Port 5999 for VNC access (optional)

### Resource Recommendations
- **CPU**: 4+ cores for concurrent worker management
- **RAM**: 4GB+ for browser instances and response processing
- **Storage**: 1GB+ for temporary files and logs
- **Network**: Stable broadband for Perplexity API calls

## Integration Examples

This server can replace existing AI API calls in applications built with:
- OpenAI Python SDK
- Anthropic Claude SDK  
- LangChain framework
- Custom REST API clients

The compatible endpoint structure ensures minimal code changes while providing enhanced capabilities through the VNC-Perplexity integration.