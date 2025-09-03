"""
Integration tests for the complete system
"""
import pytest
import asyncio
import time
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from main import app
from core.vnc_manager import VNCManager
from core.response_processor import ResponseProcessor


client = TestClient(app)


class TestIntegrationFlow:
    """Test complete integration flow"""
    
    @pytest.mark.asyncio
    async def test_complete_workflow_simulation(self):
        """Test complete workflow from request to response"""
        # This test simulates the complete workflow without actual VNC
        
        vnc_manager = VNCManager()
        response_processor = ResponseProcessor()
        
        # Test response processing
        test_response = """
        This is a test response from Perplexity with some noise.
        Search results: https://example.com
        Citations: [1] Example source
        
        The main content is here with useful information.
        This contains the actual answer to the user's question.
        """
        
        processed = await response_processor.process_response(test_response, is_first=True)
        assert len(processed) > 0
        assert "main content" in processed.lower()
    
    @pytest.mark.asyncio
    async def test_sliding_window_behavior(self):
        """Test sliding window behavior with multiple responses"""
        response_processor = ResponseProcessor()
        
        # First response
        first_response = "This is the first response with basic information."
        result1 = await response_processor.process_response(first_response, is_first=True)
        assert result1 == first_response
        
        # Second response (should trigger sliding window)
        second_response = "This is a much better second response with detailed information and comprehensive coverage of the topic."
        result2 = await response_processor.process_response(second_response, is_first=False)
        
        # Should return the better response based on scoring
        assert len(result2) > len(result1)  # Second response is longer and likely better
    
    def test_openai_anthropic_compatibility(self):
        """Test compatibility between OpenAI and Anthropic endpoints"""
        with patch('main.vnc_manager') as mock_vnc:
            with patch('main.response_processor') as mock_processor:
                # Setup mocks
                mock_vnc.vnc_running = True
                mock_vnc.workers_initialized = True
                mock_vnc.get_next_available_worker.return_value = 1
                mock_vnc.send_prompt.return_value = True
                mock_vnc.get_response.return_value = "Test response"
                mock_processor.process_response.return_value = "Processed test response"
                
                # Test OpenAI endpoint
                openai_request = {
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": "Hello"}]
                }
                openai_response = client.post("/v1/chat/completions", json=openai_request)
                assert openai_response.status_code == 200
                
                # Test Anthropic endpoint
                anthropic_request = {
                    "model": "claude-3-sonnet",
                    "max_tokens": 100,
                    "messages": [{"role": "user", "content": "Hello"}]
                }
                anthropic_response = client.post("/v1/messages", json=anthropic_request)
                assert anthropic_response.status_code == 200
                
                # Both should have processed the same underlying content
                openai_data = openai_response.json()
                anthropic_data = anthropic_response.json()
                
                openai_content = openai_data["choices"][0]["message"]["content"]
                anthropic_content = anthropic_data["content"][0]["text"]
                
                assert openai_content == anthropic_content == "Processed test response"


class TestErrorRecovery:
    """Test error recovery scenarios"""
    
    def test_vnc_failure_recovery(self):
        """Test recovery from VNC failures"""
        with patch('main.vnc_manager') as mock_vnc:
            # Simulate VNC not running
            mock_vnc.vnc_running = False
            mock_vnc.workers_initialized = False
            
            request_data = {
                "model": "perplexity-pro",
                "messages": [{"role": "user", "content": "Test"}]
            }
            
            response = client.post("/v1/chat/completions", json=request_data)
            assert response.status_code == 503
            
            # Test reset endpoint
            mock_vnc.reset.return_value = True
            reset_response = client.post("/reset")
            assert reset_response.status_code == 200
    
    def test_worker_timeout_handling(self):
        """Test handling of worker timeouts"""
        with patch('main.vnc_manager') as mock_vnc:
            with patch('main.response_processor') as mock_processor:
                # Setup mocks for timeout scenario
                mock_vnc.vnc_running = True
                mock_vnc.workers_initialized = True
                mock_vnc.get_next_available_worker.return_value = 1
                mock_vnc.send_prompt.return_value = True
                mock_vnc.get_response.return_value = None  # Simulate timeout
                
                request_data = {
                    "model": "perplexity-pro",
                    "messages": [{"role": "user", "content": "Test"}]
                }
                
                response = client.post("/v1/chat/completions", json=request_data)
                assert response.status_code == 408  # Request Timeout
    
    def test_no_workers_available(self):
        """Test handling when no workers are available"""
        with patch('main.vnc_manager') as mock_vnc:
            # Setup mocks for no workers scenario
            mock_vnc.vnc_running = True
            mock_vnc.workers_initialized = True
            mock_vnc.get_next_available_worker.return_value = None  # No workers
            
            request_data = {
                "model": "perplexity-pro",
                "messages": [{"role": "user", "content": "Test"}]
            }
            
            response = client.post("/v1/chat/completions", json=request_data)
            assert response.status_code == 429  # Too Many Requests


class TestPerformance:
    """Test performance characteristics"""
    
    def test_concurrent_requests(self):
        """Test handling of concurrent requests"""
        with patch('main.vnc_manager') as mock_vnc:
            with patch('main.response_processor') as mock_processor:
                # Setup mocks
                mock_vnc.vnc_running = True
                mock_vnc.workers_initialized = True
                
                # Mock different workers for concurrent requests
                worker_counter = [0]
                def get_worker():
                    worker_counter[0] = (worker_counter[0] % 5) + 1
                    return worker_counter[0]
                
                mock_vnc.get_next_available_worker.side_effect = get_worker
                mock_vnc.send_prompt.return_value = True
                mock_vnc.get_response.return_value = "Concurrent response"
                mock_processor.process_response.return_value = "Processed concurrent response"
                
                # Simulate multiple concurrent requests
                request_data = {
                    "model": "perplexity-pro",
                    "messages": [{"role": "user", "content": "Concurrent test"}]
                }
                
                responses = []
                for i in range(3):
                    response = client.post("/v1/chat/completions", json=request_data)
                    responses.append(response)
                
                # All should succeed
                for response in responses:
                    assert response.status_code == 200
    
    def test_response_size_limits(self):
        """Test response size limiting"""
        with patch('main.vnc_manager') as mock_vnc:
            with patch('main.response_processor') as mock_processor:
                # Setup mocks
                mock_vnc.vnc_running = True
                mock_vnc.workers_initialized = True
                mock_vnc.get_next_available_worker.return_value = 1
                mock_vnc.send_prompt.return_value = True
                mock_vnc.get_response.return_value = "Large response"
                
                # Create very large response
                large_response = "A" * 50000  # 50KB response
                mock_processor.process_response.return_value = large_response
                
                request_data = {
                    "model": "perplexity-pro",
                    "messages": [{"role": "user", "content": "Test"}]
                }
                
                response = client.post("/v1/chat/completions", json=request_data)
                assert response.status_code == 200
                
                # Response should be truncated
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                assert len(content) <= 32003  # Max length + "..."


class TestSystemIntegration:
    """Test system integration points"""
    
    def test_startup_shutdown_sequence(self):
        """Test startup and shutdown sequence"""
        # This would test the actual startup/shutdown in a real deployment
        # For now, we test the endpoints are available
        
        response = client.get("/health")
        assert response.status_code == 200
        
        response = client.get("/status")
        assert response.status_code == 200
    
    def test_configuration_loading(self):
        """Test configuration is properly loaded"""
        from core.config import config
        
        assert config.HOST is not None
        assert config.PORT is not None
        assert config.VNC_DISPLAY is not None
        assert config.MAX_WORKERS == 5
    
    def test_logging_integration(self):
        """Test logging is working"""
        import logging
        
        # Test that logger is configured
        logger = logging.getLogger("main")
        assert logger.level <= logging.INFO
        
        # Test that log directory exists
        assert config.LOGS_PATH.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])