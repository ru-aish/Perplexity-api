"""
Pydantic models for OpenAI and Anthropic API compatibility
"""
from typing import List, Optional, Dict, Any, Union, Literal
from pydantic import BaseModel, Field
from enum import Enum


# OpenAI Models
class OpenAIMessage(BaseModel):
    role: Literal["system", "user", "assistant"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")


class OpenAIChatRequest(BaseModel):
    model: str = Field(default="perplexity-pro", description="Model to use")
    messages: List[OpenAIMessage] = Field(..., description="List of messages")
    temperature: Optional[float] = Field(default=0.7, ge=0, le=2)
    max_tokens: Optional[int] = Field(default=1000, ge=1)
    stream: Optional[bool] = Field(default=False)


class OpenAIChoice(BaseModel):
    index: int
    message: OpenAIMessage
    finish_reason: Optional[str] = "stop"


class OpenAIUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class OpenAIChatResponse(BaseModel):
    id: str = Field(..., description="Unique response ID")
    object: str = "chat.completion"
    created: int = Field(..., description="Unix timestamp")
    model: str = Field(..., description="Model used")
    choices: List[OpenAIChoice]
    usage: OpenAIUsage


class OpenAIModel(BaseModel):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "perplexity-api-server"


class OpenAIModelsResponse(BaseModel):
    object: str = "list"
    data: List[OpenAIModel]


# Anthropic Models
class AnthropicMessage(BaseModel):
    role: Literal["user", "assistant"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")


class AnthropicRequest(BaseModel):
    model: str = Field(default="claude-3-sonnet", description="Model to use")
    max_tokens: int = Field(default=1000, ge=1, description="Maximum tokens to generate")
    messages: List[AnthropicMessage] = Field(..., description="List of messages")
    temperature: Optional[float] = Field(default=0.7, ge=0, le=1)
    system: Optional[str] = Field(None, description="System message")


class AnthropicContent(BaseModel):
    type: str = "text"
    text: str


class AnthropicUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class AnthropicResponse(BaseModel):
    id: str = Field(..., description="Unique response ID")
    type: str = "message"
    role: str = "assistant"
    content: List[AnthropicContent]
    model: str = Field(..., description="Model used")
    stop_reason: Optional[str] = "end_turn"
    stop_sequence: Optional[str] = None
    usage: AnthropicUsage


# Common Models
class HealthResponse(BaseModel):
    status: str = "healthy"
    vnc_running: bool = False
    workers_active: int = 0
    uptime_seconds: float = 0.0


class StatusResponse(BaseModel):
    server_status: str
    vnc_status: str
    workers: Dict[int, str]  # worker_id -> status
    temp_files: int
    last_request: Optional[str] = None


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


# Worker Management Models
class WorkerRequest(BaseModel):
    worker_id: int = Field(..., ge=1, le=5, description="Worker ID (1-5)")
    prompt: str = Field(..., min_length=1, description="Prompt to send to worker")


class WorkerResponse(BaseModel):
    worker_id: int
    status: str
    response: Optional[str] = None
    error: Optional[str] = None
    timestamp: str


# Response Processing Models
class SlidingWindowState(BaseModel):
    current_response: Optional[str] = None
    previous_response: Optional[str] = None
    response_count: int = 0
    last_updated: Optional[str] = None
    quality_score: Optional[float] = None


# Additional API Models
class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "perplexity-api-server"


class ModelListResponse(BaseModel):
    object: str = "list"
    data: List[ModelInfo]


class VNCStatus(BaseModel):
    display: str
    server_running: bool
    workers_initialized: bool
    active_workers: int


class ErrorDetail(BaseModel):
    type: str
    message: str
    code: Optional[str] = None