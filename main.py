"""
VNC-Perplexity API Server
FastAPI server with OpenAI and Anthropic compatible endpoints
"""
import asyncio
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import config
from core.vnc_manager import VNCManager
from core.response_processor import ResponseProcessor
from core.api_models import (
    OpenAIChatRequest, OpenAIChatResponse, OpenAIChoice, OpenAIMessage, OpenAIUsage,
    AnthropicRequest, AnthropicResponse,
    ModelListResponse, ModelInfo,
    HealthResponse, StatusResponse, VNCStatus,
    ErrorResponse, ErrorDetail
)


# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format=config.log_format,
    handlers=[
        logging.FileHandler(config.logs_path / "server.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Ensure directories exist
config.ensure_directories()

# Initialize core components
vnc_manager = VNCManager()
response_processor = ResponseProcessor()

# FastAPI app
app = FastAPI(
    title="VNC-Perplexity API Server",
    description="OpenAI and Anthropic compatible API using VNC + Perplexity automation",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
server_start_time = datetime.now()
request_counter = 0


# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    global request_counter
    request_counter += 1
    
    start_time = time.time()
    request_id = str(uuid.uuid4())[:8]
    
    logger.info(f"📨 [{request_id}] {request.method} {request.url.path} - Request #{request_counter}")
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(f"📤 [{request_id}] {response.status_code} - {process_time:.3f}s")
    
    return response


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize VNC environment on startup"""
    logger.info("🚀 Starting VNC-Perplexity API Server...")
    
    try:
        success = await vnc_manager.initialize()
        if success:
            logger.info("✅ Server startup completed successfully")
        else:
            logger.error("❌ VNC initialization failed during startup")
    except Exception as e:
        logger.error(f"❌ Startup error: {e}")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down VNC-Perplexity API Server...")


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    error_response = ErrorResponse(
        error=ErrorDetail(
            type="http_error",
            message=exc.detail,
            code=str(exc.status_code)
        )
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"❌ Unhandled exception: {exc}", exc_info=True)
    
    error_response = ErrorResponse(
        error=ErrorDetail(
            type="internal_error",
            message="Internal server error occurred",
            code="500"
        )
    )
    return JSONResponse(
        status_code=500,
        content=error_response.dict()
    )


# Helper functions
async def get_available_worker() -> int:
    """Get next available worker with timeout"""
    max_attempts = 10
    for attempt in range(max_attempts):
        worker_id = await vnc_manager.get_next_available_worker()
        if worker_id is not None:
            return worker_id
        
        if attempt < max_attempts - 1:
            await asyncio.sleep(1)  # Wait before retry
    
    raise HTTPException(
        status_code=429,
        detail="No workers available - all are busy"
    )


def create_openai_response(content: str, model: str, request_id: str) -> OpenAIChatResponse:
    """Create OpenAI compatible response"""
    message = OpenAIMessage(role="assistant", content=content)
    choice = OpenAIChoice(
        index=0,
        message=message,
        finish_reason="stop"
    )
    usage = OpenAIUsage(
        prompt_tokens=len(content.split()) // 2,  # Rough estimate
        completion_tokens=len(content.split()),
        total_tokens=len(content.split()) * 1.5
    )
    
    return OpenAIChatResponse(
        id=request_id,
        model=model,
        created=int(time.time()),
        choices=[choice],
        usage=usage
    )


def create_anthropic_response(content: str, model: str, request_id: str) -> AnthropicResponse:
    """Create Anthropic compatible response"""
    return AnthropicResponse(
        id=request_id,
        model=model,
        content=[{"type": "text", "text": content}],
        stop_reason="end_turn",
        usage={
            "input_tokens": len(content.split()) // 2,
            "output_tokens": len(content.split())
        }
    )


# API Endpoints

# Health & Status endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Server health check"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now()
    )


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """Get detailed system status"""
    vnc_status_data = await vnc_manager.get_status()
    
    vnc_status = VNCStatus(
        vnc_running=vnc_status_data["vnc_running"],
        workers_initialized=vnc_status_data["workers_initialized"],
        active_workers=vnc_status_data["active_workers"],
        last_activity=vnc_status_data["last_activity"]
    )
    
    return StatusResponse(
        server=HealthResponse(status="healthy", timestamp=datetime.now()),
        vnc=vnc_status,
        system={
            "uptime_seconds": (datetime.now() - server_start_time).total_seconds(),
            "requests_processed": request_counter,
            "config": {
                "max_workers": config.MAX_WORKERS,
                "vnc_display": config.VNC_DISPLAY
            }
        }
    )


@app.post("/reset")
async def reset_system():
    """Reset VNC environment"""
    try:
        logger.info("🔄 Resetting system...")
        
        # Reset VNC manager
        vnc_success = await vnc_manager.reset()
        
        # Reset response processor
        await response_processor.reset()
        
        if vnc_success:
            return {"status": "success", "message": "System reset completed"}
        else:
            raise HTTPException(
                status_code=503,
                detail="System reset failed"
            )
    except Exception as e:
        logger.error(f"❌ Reset error: {e}")
        raise HTTPException(status_code=500, detail=f"Reset failed: {str(e)}")


# Model endpoints
@app.get("/v1/models", response_model=ModelListResponse)
async def list_models():
    """List available models (OpenAI & Anthropic compatible)"""
    models = [
        ModelInfo(
            id="perplexity-pro",
            created=int(server_start_time.timestamp()),
            owned_by="vnc-perplexity-server"
        ),
        ModelInfo(
            id="claude-3-sonnet",
            created=int(server_start_time.timestamp()),
            owned_by="vnc-perplexity-server"
        ),
        ModelInfo(
            id="gpt-4",
            created=int(server_start_time.timestamp()),
            owned_by="vnc-perplexity-server"
        )
    ]
    
    return ModelListResponse(data=models)


# OpenAI compatible endpoints
@app.post("/v1/chat/completions", response_model=OpenAIChatResponse)
async def openai_chat_completions(request: OpenAIChatRequest):
    """OpenAI compatible chat completions endpoint"""
    request_id = f"chatcmpl-{uuid.uuid4().hex[:16]}"
    
    try:
        logger.info(f"🤖 OpenAI chat request - Model: {request.model}")
        
        # Validate VNC system
        if not vnc_manager.vnc_running or not vnc_manager.workers_initialized:
            raise HTTPException(
                status_code=503,
                detail="VNC system not available"
            )
        
        # Extract prompt from messages
        if not request.messages:
            raise HTTPException(status_code=400, detail="No messages provided")
        
        # Combine messages into a single prompt
        prompt_parts = []
        for msg in request.messages:
            if msg.role == "system":
                prompt_parts.append(f"System: {msg.content}")
            elif msg.role == "user":
                prompt_parts.append(f"User: {msg.content}")
        
        prompt = "\n\n".join(prompt_parts)
        
        if len(prompt) > config.MAX_PROMPT_LENGTH:
            raise HTTPException(
                status_code=400,
                detail=f"Prompt too long. Maximum {config.MAX_PROMPT_LENGTH} characters."
            )
        
        logger.info(f"📝 Processing prompt ({len(prompt)} chars)")
        
        # Get available worker
        worker_id = await get_available_worker()
        
        # Send prompt to worker
        success = await vnc_manager.send_prompt(worker_id, prompt)
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to send prompt to worker"
            )
        
        # Wait for processing (give time for Perplexity to respond)
        await asyncio.sleep(config.response_timeout // 4)  # Wait 1/4 of timeout
        
        # Get response from worker
        raw_response = await vnc_manager.get_response(worker_id)
        if not raw_response:
            raise HTTPException(
                status_code=408,
                detail="Worker response timeout"
            )
        
        # Process response through sliding window
        final_response = await response_processor.process_response(raw_response)
        
        if len(final_response) > config.max_response_length:
            final_response = final_response[:config.max_response_length] + "..."
        
        logger.info(f"✅ Response generated ({len(final_response)} chars)")
        
        # Create OpenAI compatible response
        return create_openai_response(final_response, request.model, request_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Chat completion error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@app.post("/v1/completions")
async def openai_completions(request: dict):
    """OpenAI compatible text completions endpoint"""
    # Convert to chat format and delegate
    chat_request = OpenAIChatRequest(
        model=request.get("model", "perplexity-pro"),
        messages=[OpenAIMessage(role="user", content=request.get("prompt", ""))],
        temperature=request.get("temperature", 0.7),
        max_tokens=request.get("max_tokens", 4000)
    )
    
    chat_response = await openai_chat_completions(chat_request)
    
    # Convert back to completions format
    return {
        "id": chat_response.id,
        "object": "text_completion",
        "created": chat_response.created,
        "model": chat_response.model,
        "choices": [
            {
                "text": chat_response.choices[0].message.content,
                "index": 0,
                "finish_reason": chat_response.choices[0].finish_reason
            }
        ],
        "usage": chat_response.usage.dict()
    }


# Anthropic compatible endpoints
@app.post("/v1/messages", response_model=AnthropicResponse)
async def anthropic_messages(request: AnthropicRequest):
    """Anthropic compatible messages endpoint"""
    request_id = f"msg_{uuid.uuid4().hex[:16]}"
    
    try:
        logger.info(f"🧠 Anthropic message request - Model: {request.model}")
        
        # Convert to OpenAI format
        openai_messages = []
        
        if request.system:
            openai_messages.append(OpenAIMessage(role="system", content=request.system))
        
        for msg in request.messages:
            openai_messages.append(OpenAIMessage(role=msg.role, content=msg.content))
        
        # Create OpenAI request
        openai_request = OpenAIChatRequest(
            model=request.model,
            messages=openai_messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        # Process through OpenAI endpoint
        openai_response = await openai_chat_completions(openai_request)
        
        # Convert to Anthropic format
        content = openai_response.choices[0].message.content
        
        return create_anthropic_response(content, request.model, request_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Anthropic message error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with server information"""
    return {
        "name": "VNC-Perplexity API Server",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "openai": ["/v1/chat/completions", "/v1/completions", "/v1/models"],
            "anthropic": ["/v1/messages", "/v1/models"],
            "system": ["/health", "/status", "/reset"]
        },
        "docs": "/docs"
    }


if __name__ == "__main__":
    logger.info("🚀 Starting VNC-Perplexity API Server...")
    
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=False,  # Set to True for development
        log_level="info"
    )