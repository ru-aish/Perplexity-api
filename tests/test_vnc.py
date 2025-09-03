"""
Test VNC Manager functionality
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from pathlib import Path

from core.vnc_manager import VNCManager
from core.config import config


@pytest.fixture
def vnc_manager():
    """Create VNC manager instance for testing"""
    return VNCManager()


class TestVNCManagerInitialization:
    """Test VNC manager initialization"""
    
    @pytest.mark.asyncio
    async def test_init(self, vnc_manager):
        """Test VNC manager initialization"""
        assert vnc_manager.workers == {1: 'Searcher1', 2: 'Searcher2', 3: 'Searcher3', 
                                     4: 'Searcher4', 5: 'Searcher5'}
        assert len(vnc_manager.worker_status) == 5
        assert not vnc_manager.vnc_running
        assert not vnc_manager.workers_initialized
    
    @pytest.mark.asyncio
    @patch('core.vnc_manager.VNCManager._check_vnc_server')
    @patch('core.vnc_manager.VNCManager._start_vnc_server')
    @patch('core.vnc_manager.VNCManager._initialize_workers')
    async def test_initialize_success(self, mock_init_workers, mock_start_vnc, 
                                    mock_check_vnc, vnc_manager):
        """Test successful initialization"""
        mock_check_vnc.return_value = False
        mock_start_vnc.return_value = True
        mock_init_workers.return_value = True
        
        result = await vnc_manager.initialize()
        
        assert result is True
        assert vnc_manager.vnc_running is True
        assert vnc_manager.workers_initialized is True
    
    @pytest.mark.asyncio
    @patch('core.vnc_manager.VNCManager._check_vnc_server')
    async def test_initialize_vnc_already_running(self, mock_check_vnc, vnc_manager):
        """Test initialization when VNC already running"""
        mock_check_vnc.return_value = True
        
        with patch.object(vnc_manager, '_initialize_workers', return_value=True):
            result = await vnc_manager.initialize()
        
        assert result is True
        assert vnc_manager.vnc_running is True


class TestVNCServerManagement:
    """Test VNC server management"""
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_exec')
    async def test_check_vnc_server_running(self, mock_subprocess, vnc_manager):
        """Test checking VNC server when running"""
        mock_process = AsyncMock()
        mock_process.wait.return_value = None
        mock_process.returncode = 0
        mock_subprocess.return_value = mock_process
        
        result = await vnc_manager._check_vnc_server()
        assert result is True
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_exec')
    async def test_check_vnc_server_not_running(self, mock_subprocess, vnc_manager):
        """Test checking VNC server when not running"""
        mock_process = AsyncMock()
        mock_process.wait.return_value = None
        mock_process.returncode = 1
        mock_subprocess.return_value = mock_process
        
        result = await vnc_manager._check_vnc_server()
        assert result is False
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_exec')
    @patch('asyncio.sleep')
    async def test_start_vnc_server_success(self, mock_sleep, mock_subprocess, vnc_manager):
        """Test successful VNC server start"""
        mock_process = AsyncMock()
        mock_process.wait.return_value = None
        mock_subprocess.return_value = mock_process
        
        # Mock script exists
        with patch.object(Path, 'exists', return_value=True):
            # Mock VNC check returns True after start
            with patch.object(vnc_manager, '_check_vnc_server', return_value=True):
                result = await vnc_manager._start_vnc_server()
        
        assert result is True


class TestWorkerManagement:
    """Test worker management"""
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_exec')
    async def test_initialize_workers_firefox_running(self, mock_subprocess, vnc_manager):
        """Test worker initialization when Firefox already running"""
        mock_process = AsyncMock()
        mock_process.wait.return_value = None
        mock_process.returncode = 0  # Firefox is running
        mock_subprocess.return_value = mock_process
        
        result = await vnc_manager._initialize_workers()
        
        assert result is True
        for worker_id in vnc_manager.workers:
            assert vnc_manager.worker_status[worker_id] == 'ready'
    
    @pytest.mark.asyncio
    async def test_get_next_available_worker(self, vnc_manager):
        """Test getting next available worker"""
        vnc_manager.worker_status = {1: 'ready', 2: 'working', 3: 'ready', 4: 'error', 5: 'processing'}
        
        worker_id = await vnc_manager.get_next_available_worker()
        assert worker_id in [1, 3]  # Either worker 1 or 3
    
    @pytest.mark.asyncio
    async def test_get_next_available_worker_none_available(self, vnc_manager):
        """Test getting worker when none available"""
        vnc_manager.worker_status = {1: 'working', 2: 'working', 3: 'processing', 4: 'error', 5: 'working'}
        
        worker_id = await vnc_manager.get_next_available_worker()
        assert worker_id is None


class TestPromptSending:
    """Test prompt sending functionality"""
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_exec')
    async def test_send_prompt_success(self, mock_subprocess, vnc_manager):
        """Test successful prompt sending"""
        mock_process = AsyncMock()
        mock_process.wait.return_value = None
        mock_subprocess.return_value = mock_process
        
        vnc_manager.worker_status[1] = 'ready'
        
        # Mock script exists
        with patch.object(Path, 'exists', return_value=True):
            result = await vnc_manager.send_prompt(1, "Test prompt")
        
        assert result is True
        assert vnc_manager.worker_status[1] == 'processing'
    
    @pytest.mark.asyncio
    async def test_send_prompt_invalid_worker(self, vnc_manager):
        """Test sending prompt to invalid worker"""
        result = await vnc_manager.send_prompt(99, "Test prompt")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_send_prompt_script_not_found(self, vnc_manager):
        """Test sending prompt when script not found"""
        vnc_manager.worker_status[1] = 'ready'
        
        with patch.object(Path, 'exists', return_value=False):
            result = await vnc_manager.send_prompt(1, "Test prompt")
        
        assert result is False


class TestResponseRetrieval:
    """Test response retrieval functionality"""
    
    @pytest.mark.asyncio
    @patch('pyperclip.copy')
    @patch('pyperclip.paste')
    @patch('asyncio.sleep')
    async def test_get_response_success(self, mock_sleep, mock_paste, mock_copy, vnc_manager):
        """Test successful response retrieval"""
        mock_paste.return_value = "This is a test response from Perplexity with enough content."
        
        with patch.object(vnc_manager, '_activate_worker_tab'):
            with patch.object(vnc_manager, '_position_at_content'):
                with patch.object(vnc_manager, '_copy_content'):
                    result = await vnc_manager.get_response(1)
        
        assert result == "This is a test response from Perplexity with enough content."
        assert vnc_manager.worker_status[1] == 'ready'
    
    @pytest.mark.asyncio
    @patch('pyperclip.copy')
    @patch('pyperclip.paste')
    async def test_get_response_empty(self, mock_paste, mock_copy, vnc_manager):
        """Test response retrieval with empty response"""
        mock_paste.return_value = ""
        
        with patch.object(vnc_manager, '_activate_worker_tab'):
            with patch.object(vnc_manager, '_position_at_content'):
                with patch.object(vnc_manager, '_copy_content'):
                    result = await vnc_manager.get_response(1)
        
        assert result is None
        assert vnc_manager.worker_status[1] == 'ready'
    
    @pytest.mark.asyncio
    async def test_get_response_invalid_worker(self, vnc_manager):
        """Test response retrieval with invalid worker"""
        result = await vnc_manager.get_response(99)
        assert result is None


class TestStatusAndReset:
    """Test status and reset functionality"""
    
    @pytest.mark.asyncio
    async def test_get_status(self, vnc_manager):
        """Test status retrieval"""
        vnc_manager.vnc_running = True
        vnc_manager.workers_initialized = True
        vnc_manager.worker_status = {1: 'ready', 2: 'working', 3: 'ready', 4: 'ready', 5: 'processing'}
        
        status = await vnc_manager.get_status()
        
        assert status["vnc_running"] is True
        assert status["workers_initialized"] is True
        assert status["active_workers"] == 5  # All workers are active
        assert "worker_status" in status
    
    @pytest.mark.asyncio
    async def test_reset(self, vnc_manager):
        """Test system reset"""
        with patch.object(vnc_manager, 'initialize', return_value=True):
            result = await vnc_manager.reset()
        
        assert result is True
        for worker_id in vnc_manager.workers:
            assert vnc_manager.worker_status[worker_id] == 'idle'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])