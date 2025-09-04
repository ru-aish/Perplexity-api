#!/usr/bin/env python3
"""
Test the VNC-Perplexity API Server endpoints without VNC
Quick API test with mock responses
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import time
import uuid
from core.api_models import *

# Create test app without VNC dependencies
app = FastAPI(
    title="VNC-Perplexity API Server (Test Mode)",
    description="Testing API endpoints with mock responses",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "vnc_running": False,
        "workers_active": 0,
        "uptime_seconds": 0.0,
        "mode": "test"
    }

@app.post("/v1/chat/completions")
async def openai_chat_completions(request: OpenAIChatRequest):
    """OpenAI compatible chat completions - MOCK VERSION"""
    
    # Extract the user's question
    user_message = None
    for msg in request.messages:
        if msg.role == "user":
            user_message = msg.content
            break
    
    # Mock response based on the question
    if "capital" in user_message.lower() and "india" in user_message.lower():
        mock_response = "The capital of India is New Delhi. New Delhi serves as the seat of all three branches of the Government of India."
    else:
        mock_response = f"This is a mock response for: {user_message}"
    
    return OpenAIChatResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
        created=int(time.time()),
        model=request.model,
        choices=[
            OpenAIChoice(
                index=0,
                message=OpenAIMessage(
                    role="assistant",
                    content=mock_response
                ),
                finish_reason="stop"
            )
        ],
        usage=OpenAIUsage(
            prompt_tokens=len(user_message.split()) if user_message else 0,
            completion_tokens=len(mock_response.split()),
            total_tokens=len(user_message.split()) + len(mock_response.split()) if user_message else len(mock_response.split())
        )
    )

@app.post("/v1/messages")
async def anthropic_messages(request: AnthropicRequest):
    """Anthropic compatible messages - MOCK VERSION"""
    
    # Extract the user's question
    user_message = None
    for msg in request.messages:
        if msg.role == "user":
            user_message = msg.content
            break
    
    # Mock response based on the question
    if "capital" in user_message.lower() and "india" in user_message.lower():
        mock_response = "The capital of India is New Delhi. It's located in the northern part of the country and serves as the political and administrative center."
    else:
        mock_response = f"This is a mock Anthropic response for: {user_message}"
    
    return AnthropicResponse(
        id=f"msg_{uuid.uuid4().hex[:8]}",
        model=request.model,
        content=[
            AnthropicContent(
                type="text",
                text=mock_response
            )
        ],
        usage=AnthropicUsage(
            input_tokens=len(user_message.split()) if user_message else 0,
            output_tokens=len(mock_response.split())
        )
    )

@app.get("/v1/models")
async def list_models():
    """List available models"""
    return ModelListResponse(
        object="list",
        data=[
            ModelInfo(
                id="perplexity-pro",
                created=int(time.time()),
                owned_by="perplexity-api-server"
            ),
            ModelInfo(
                id="claude-3-sonnet",
                created=int(time.time()),
                owned_by="perplexity-api-server"
            )
        ]
    )

if __name__ == "__main__":
    print("🧪 Starting VNC-Perplexity API Server in TEST MODE")
    print("📝 This version uses mock responses for API testing")
    print("🌐 Server will be available at: http://localhost:8000")
    print("")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )