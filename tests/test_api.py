"""
Test API endpoints
"""
import pytest
import httpx
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from main import app
from core.api_models import OpenAIChatRequest, OpenAIMessage, AnthropicRequest, AnthropicMessage


client = TestClient(app)


class TestHealthEndpoints:
    """Test health and status endpoints"""
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "VNC-Perplexity API Server"
        assert "endpoints" in data
    
    @patch('main.vnc_manager')
    def test_status_endpoint(self, mock_vnc_manager):
        """Test status endpoint"""
        mock_vnc_manager.get_status.return_value = {
            "vnc_running": True,
            "workers_initialized": True,
            "active_workers": 5,
            "last_activity": None
        }
        
        response = client.get("/status")
        assert response.status_code == 200
        data = response.json()
        assert "server" in data
        assert "vnc" in data
        assert "system" in data


class TestModelEndpoints:
    """Test model listing endpoints"""
    
    def test_list_models(self):
        """Test model listing"""
        response = client.get("/v1/models")
        assert response.status_code == 200
        data = response.json()
        assert data["object"] == "list"
        assert len(data["data"]) >= 3
        
        model_ids = [model["id"] for model in data["data"]]
        assert "perplexity-pro" in model_ids
        assert "claude-3-sonnet" in model_ids
        assert "gpt-4" in model_ids


class TestOpenAIEndpoints:
    """Test OpenAI compatible endpoints"""
    
    @patch('main.vnc_manager')
    @patch('main.response_processor')
    def test_chat_completions_success(self, mock_response_processor, mock_vnc_manager):
        """Test successful chat completion"""
        # Mock VNC manager
        mock_vnc_manager.vnc_running = True
        mock_vnc_manager.workers_initialized = True
        mock_vnc_manager.get_next_available_worker.return_value = 1
        mock_vnc_manager.send_prompt.return_value = True
        mock_vnc_manager.get_response.return_value = "This is a test response from Perplexity."
        
        # Mock response processor
        mock_response_processor.process_response.return_value = "This is a clean test response."
        
        request_data = {
            "model": "perplexity-pro",
            "messages": [
                {"role": "user", "content": "Hello, how are you?"}
            ],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        response = client.post("/v1/chat/completions", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["object"] == "chat.completion"
        assert len(data["choices"]) == 1
        assert data["choices"][0]["message"]["role"] == "assistant"
        assert data["choices"][0]["message"]["content"] == "This is a clean test response."
        assert "usage" in data
    
    def test_chat_completions_no_messages(self):
        """Test chat completion with no messages"""
        request_data = {
            "model": "perplexity-pro",
            "messages": []
        }
        
        response = client.post("/v1/chat/completions", json=request_data)
        assert response.status_code == 400
    
    @patch('main.vnc_manager')
    def test_chat_completions_vnc_not_available(self, mock_vnc_manager):
        """Test chat completion when VNC is not available"""
        mock_vnc_manager.vnc_running = False
        mock_vnc_manager.workers_initialized = False
        
        request_data = {
            "model": "perplexity-pro",
            "messages": [
                {"role": "user", "content": "Hello"}
            ]
        }
        
        response = client.post("/v1/chat/completions", json=request_data)
        assert response.status_code == 503
    
    @patch('main.vnc_manager')
    def test_chat_completions_no_workers(self, mock_vnc_manager):
        """Test chat completion when no workers available"""
        mock_vnc_manager.vnc_running = True
        mock_vnc_manager.workers_initialized = True
        mock_vnc_manager.get_next_available_worker.return_value = None
        
        request_data = {
            "model": "perplexity-pro",
            "messages": [
                {"role": "user", "content": "Hello"}
            ]
        }
        
        response = client.post("/v1/chat/completions", json=request_data)
        assert response.status_code == 429


class TestAnthropicEndpoints:
    """Test Anthropic compatible endpoints"""
    
    @patch('main.vnc_manager')
    @patch('main.response_processor')
    def test_messages_success(self, mock_response_processor, mock_vnc_manager):
        """Test successful Anthropic message"""
        # Mock VNC manager
        mock_vnc_manager.vnc_running = True
        mock_vnc_manager.workers_initialized = True
        mock_vnc_manager.get_next_available_worker.return_value = 1
        mock_vnc_manager.send_prompt.return_value = True
        mock_vnc_manager.get_response.return_value = "This is a test response."
        
        # Mock response processor
        mock_response_processor.process_response.return_value = "This is a clean response."
        
        request_data = {
            "model": "claude-3-sonnet",
            "max_tokens": 100,
            "messages": [
                {"role": "user", "content": "Hello Claude!"}
            ],
            "system": "You are a helpful assistant."
        }
        
        response = client.post("/v1/messages", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["type"] == "message"
        assert data["role"] == "assistant"
        assert len(data["content"]) == 1
        assert data["content"][0]["text"] == "This is a clean response."
        assert "usage" in data


class TestErrorHandling:
    """Test error handling scenarios"""
    
    def test_invalid_endpoint(self):
        """Test invalid endpoint"""
        response = client.get("/invalid")
        assert response.status_code == 404
    
    def test_invalid_json(self):
        """Test invalid JSON in request"""
        response = client.post(
            "/v1/chat/completions",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
    
    @patch('main.vnc_manager')
    def test_reset_success(self, mock_vnc_manager):
        """Test successful system reset"""
        mock_vnc_manager.reset.return_value = True
        
        response = client.post("/reset")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
    
    @patch('main.vnc_manager')
    def test_reset_failure(self, mock_vnc_manager):
        """Test failed system reset"""
        mock_vnc_manager.reset.return_value = False
        
        response = client.post("/reset")
        assert response.status_code == 503


if __name__ == "__main__":
    pytest.main([__file__, "-v"])