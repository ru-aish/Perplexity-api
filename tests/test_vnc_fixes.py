#!/usr/bin/env python3
"""
Test cases for VNC Manager fixes - Response Recognition & Download Method
"""
import pytest
import asyncio
import tempfile
import os
import re
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.vnc_manager import VNCManager
from core.config import config


class TestVNCManagerFixes:
    """Test VNC Manager fixes for mouse clicking, download method, and response recognition"""
    
    @pytest.fixture
    def vnc_manager(self):
        """Create VNC manager instance for testing"""
        return VNCManager()
    
    @pytest.fixture
    def sample_perplexity_html(self):
        """Sample HTML content from Perplexity with typical structure"""
        return """
        <html>
        <head><title>Perplexity AI</title></head>
        <body>
            <nav>Home Finance Travel Academic Library Discover</nav>
            <div class="content">
                <div class="question">What is the capital of Japan?</div>
                <div class="stats">5 words | 29 characters</div>
                <div class="answer">
                    Tokyo is the capital of Japan. It is the most populous metropolitan area 
                    in the world and serves as the political, economic, and cultural center 
                    of the country. The city was formerly known as Edo before being renamed 
                    Tokyo in 1868 when it became the imperial capital.
                </div>
                <div class="related">Related: What is the population of Tokyo?</div>
                <div class="citations">[1] Japan Tourism Agency</div>
            </div>
        </body>
        </html>
        """
    
    @pytest.fixture
    def sample_perplexity_text(self):
        """Sample text content extracted from Perplexity with noise"""
        return """
        Perplexity AI
        Home Finance Travel Academic Library Discover Spaces Account
        Drop your files here
        What is the capital of Japan?
        5 words | 29 characters
        /what is the capital of japan
        Tokyo is the capital of Japan. It is the most populous metropolitan area 
        in the world and serves as the political, economic, and cultural center 
        of the country. The city was formerly known as Edo before being renamed 
        Tokyo in 1868 when it became the imperial capital.
        Related
        What is the population of Tokyo?
        How many districts are in Tokyo?
        Details
        Citations
        [1] Japan Tourism Agency
        https://www.jta.go.jp
        searcher1-20241204_143022
        """
    
    async def test_position_at_content_no_mouse_click(self, vnc_manager):
        """Test that _position_at_content doesn't perform mouse clicking"""
        
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = AsyncMock()
            mock_subprocess.return_value = mock_process
            
            # Call the method
            await vnc_manager._position_at_content(1)
            
            # Verify subprocess calls
            calls = mock_subprocess.call_args_list
            
            # Should have 2 calls: End key and Ctrl+End key
            assert len(calls) == 2
            
            # Check that no mouse commands were executed
            for call in calls:
                args = call[0]
                assert "mousemove" not in args
                assert "click" not in args
                
            # Verify correct key commands
            assert calls[0][0] == ("xdotool", "key", "End")
            assert calls[1][0] == ("xdotool", "key", "ctrl+End")
    
    async def test_perplexity_content_extraction_from_html(self, vnc_manager, sample_perplexity_html):
        """Test enhanced HTML content extraction with pattern recognition"""
        
        # Test the extraction method
        result = await vnc_manager._extract_perplexity_content_from_html(sample_perplexity_html)
        
        # Should extract clean answer without navigation elements
        assert "Tokyo is the capital of Japan" in result
        assert "political, economic, and cultural center" in result
        
        # Should NOT contain navigation elements
        assert "Home Finance Travel" not in result
        assert "Related:" not in result
        assert "[1]" not in result  # Citations removed
        assert "Drop your files" not in result
    
    async def test_perplexity_answer_extraction_from_text(self, vnc_manager, sample_perplexity_text):
        """Test pattern-based answer extraction from text content"""
        
        result = await vnc_manager._extract_perplexity_answer_from_text(sample_perplexity_text)
        
        # Should extract the main answer
        assert result is not None
        assert "Tokyo is the capital of Japan" in result
        assert "most populous metropolitan area" in result
        
        # Should remove noise elements
        assert "Home Finance Travel" not in result
        assert "Drop your files" not in result
        assert "5 words | 29 characters" not in result
        assert "/what is the capital" not in result
        assert "searcher1-" not in result
        assert "[1]" not in result
    
    async def test_download_method_integration(self, vnc_manager):
        """Test the complete download method workflow"""
        
        with patch('asyncio.create_subprocess_exec') as mock_subprocess, \
             patch('builtins.open', create=True) as mock_open, \
             patch('pathlib.Path.exists') as mock_exists, \
             patch('pathlib.Path.unlink') as mock_unlink:
            
            # Mock subprocess calls
            mock_process = AsyncMock()
            mock_subprocess.return_value = mock_process
            
            # Mock file operations
            mock_exists.return_value = True
            
            # Mock file content
            sample_html = """
            <html><body>
            <div>What is cloud computing?</div>
            <div>Cloud computing is the delivery of computing services over the internet.</div>
            </body></html>
            """
            
            mock_file = MagicMock()
            mock_file.read.return_value = sample_html
            mock_file.__enter__.return_value = mock_file
            mock_open.return_value = mock_file
            
            # Mock temp directory
            with patch.object(config, 'temp_dir', Path('/tmp')):
                result = await vnc_manager.get_response_with_download(1)
            
            # Should return extracted content
            assert result is not None
            assert len(result) > 0
            
            # Verify key download steps were called
            subprocess_calls = mock_subprocess.call_args_list
            
            # Should include Ctrl+S for save
            save_calls = [call for call in subprocess_calls if 'ctrl+s' in str(call)]
            assert len(save_calls) > 0
            
            # Should include Return key for confirming save
            return_calls = [call for call in subprocess_calls if 'Return' in str(call)]
            assert len(return_calls) > 0
    
    async def test_process_query_with_download_uses_download_method(self, vnc_manager):
        """Test that process_query_with_download actually uses download method"""
        
        with patch.object(vnc_manager, 'get_next_available_worker', return_value=1), \
             patch.object(vnc_manager, 'send_prompt', return_value=True), \
             patch.object(vnc_manager, 'get_response_with_download', return_value="Test response") as mock_download, \
             patch.object(vnc_manager.response_detector, 'wait_for_response_completion', return_value=True), \
             patch('asyncio.sleep'):
            
            # Process a query
            result = await vnc_manager.process_query_with_download("Test question")
            
            # Should use download method
            mock_download.assert_called_once_with(1)
            
            # Should return successful response
            assert result.status == "success"
            assert result.response == "Test response"
            assert result.worker_id == 1
    
    def test_answer_pattern_recognition_quality(self, vnc_manager):
        """Test quality of answer pattern recognition with various formats"""
        
        test_cases = [
            {
                "name": "Standard Q&A format",
                "input": """
                Home Finance Travel
                What is machine learning?
                8 words | 45 characters
                Machine learning is a subset of artificial intelligence that enables 
                computers to learn and improve from experience without being explicitly 
                programmed. It uses algorithms to analyze data and make predictions.
                Related
                What are types of machine learning?
                """,
                "expected_contains": ["Machine learning is a subset", "algorithms to analyze data"]
            },
            {
                "name": "Complex answer with details",
                "input": """
                Perplexity AI Search
                How does blockchain work?
                searcher2-timestamp
                Blockchain is a distributed ledger technology that maintains a continuously 
                growing list of records, called blocks, which are linked and secured using 
                cryptography. Each block contains a cryptographic hash of the previous block, 
                a timestamp, and transaction data.
                Details
                Citations [1] Bitcoin Whitepaper
                """,
                "expected_contains": ["distributed ledger technology", "cryptographic hash"]
            },
            {
                "name": "Short answer format",
                "input": """
                What is 2+2?
                1 word | 5 characters  
                /what is 2+2
                Four. This is basic arithmetic.
                Related: What is 3+3?
                """,
                "expected_contains": ["Four", "basic arithmetic"]
            }
        ]
        
        for case in test_cases:
            # Use asyncio.run for the async method
            result = asyncio.run(vnc_manager._extract_perplexity_answer_from_text(case["input"]))
            
            assert result is not None, f"Failed to extract answer for: {case['name']}"
            
            for expected_text in case["expected_contains"]:
                assert expected_text in result, f"Missing expected text '{expected_text}' in result for: {case['name']}"
            
            # Should not contain noise
            assert "Home Finance Travel" not in result
            assert "searcher" not in result
            assert "Related:" not in result
    
    async def test_no_clipboard_operations_in_download_method(self, vnc_manager):
        """Test that download method doesn't use clipboard operations"""
        
        with patch('asyncio.create_subprocess_exec') as mock_subprocess, \
             patch('builtins.open', create=True), \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.unlink'):
            
            mock_process = AsyncMock()
            mock_subprocess.return_value = mock_process
            
            await vnc_manager.get_response_with_download(1)
            
            # Verify no clipboard operations
            subprocess_calls = mock_subprocess.call_args_list
            
            for call in subprocess_calls:
                args = call[0]
                # Should not contain clipboard operations
                assert "xclip" not in args
                assert "ctrl+c" not in args
                assert "ctrl+a" not in args
    
    def test_response_quality_metrics(self, vnc_manager):
        """Test that response extraction improves quality metrics"""
        
        # Raw noisy response
        noisy_response = """
        Perplexity AI Home Finance Travel Academic
        searcher1-20241204_143022
        What is the capital of France?
        6 words | 32 characters
        /what is the capital of france
        Paris is the capital and most populous city of France. It is located in 
        the north-central part of the country and serves as the political, 
        economic, and cultural center. The city has a population of over 2 million.
        Related
        What is the population of Paris?
        Details
        Citations [1] INSEE France
        """
        
        # Extract clean answer
        clean_answer = asyncio.run(vnc_manager._extract_perplexity_answer_from_text(noisy_response))
        
        # Quality checks
        assert clean_answer is not None
        assert len(clean_answer) > 100  # Substantial content
        assert "Paris is the capital" in clean_answer
        assert "political, economic, and cultural" in clean_answer
        
        # Noise removal checks
        assert "Perplexity AI" not in clean_answer
        assert "searcher1-" not in clean_answer
        assert "/what is the capital" not in clean_answer
        assert "Related" not in clean_answer
        assert "[1]" not in clean_answer


if __name__ == "__main__":
    """Run tests directly"""
    print("🧪 Running VNC Manager fixes tests...")
    
    async def run_tests():
        # Test critical fixes
        vnc_manager = VNCManager()
        
        print("\n1. Testing mouse clicking removal...")
        try:
            await test_position_content_no_click(vnc_manager)
            print("✅ Mouse clicking successfully removed")
        except Exception as e:
            print(f"❌ Mouse clicking test failed: {e}")
        
        print("\n2. Testing pattern extraction...")
        sample_text = """
        What is Python?
        Python is a high-level programming language known for its simplicity 
        and readability. It supports multiple programming paradigms.
        Related: What are Python libraries?
        """
        
        try:
            result = await vnc_manager._extract_perplexity_answer_from_text(sample_text)
            if result and "high-level programming language" in result:
                print("✅ Pattern extraction working correctly")
            else:
                print("❌ Pattern extraction not working properly")
        except Exception as e:
            print(f"❌ Pattern extraction failed: {e}")
        
        print("\n🏁 Quick tests completed!")
    
    # Run the async tests
    asyncio.run(run_tests())


async def test_position_content_no_click(vnc_manager):
    """Quick test for mouse clicking removal"""
    with patch('asyncio.create_subprocess_exec') as mock_subprocess:
        mock_process = AsyncMock()
        mock_subprocess.return_value = mock_process
        
        await vnc_manager._position_at_content(1)
        
        calls = mock_subprocess.call_args_list
        for call in calls:
            args = call[0]
            if "mousemove" in args or "click" in args:
                raise AssertionError("Mouse clicking still present!")