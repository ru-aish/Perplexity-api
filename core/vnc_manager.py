"""
VNC Manager for Perplexity Automation
"""
import asyncio
import os
import subprocess
import time
import logging
import pyperclip
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime

from .config import config
from .api_models import WorkerRequest, WorkerResponse


logger = logging.getLogger(__name__)


class VNCManager:
    """Manages VNC environment and Perplexity workers"""
    
    def __init__(self):
        self.config = config
        self.workers = {1: 'Searcher1', 2: 'Searcher2', 3: 'Searcher3', 
                       4: 'Searcher4', 5: 'Searcher5'}
        self.worker_status = {i: 'idle' for i in range(1, 6)}
        self.vnc_running = False
        self.workers_initialized = False
        self.last_activity = None
        self._worker_lock = asyncio.Lock()
        
    async def initialize(self) -> bool:
        """Initialize VNC environment and workers"""
        logger.info("🔧 Initializing VNC environment...")
        
        try:
            # Check if VNC is already running
            if await self._check_vnc_server():
                logger.info("✅ VNC server already running")
                self.vnc_running = True
            else:
                # Start VNC server
                if not await self._start_vnc_server():
                    logger.error("❌ Failed to start VNC server")
                    return False
                self.vnc_running = True
            
            # Initialize workers
            if not await self._initialize_workers():
                logger.error("❌ Failed to initialize workers")
                return False
            
            self.workers_initialized = True
            logger.info("✅ VNC environment initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ VNC initialization failed: {e}")
            return False
    
    async def _check_vnc_server(self) -> bool:
        """Check if VNC server is running"""
        try:
            result = await asyncio.create_subprocess_exec(
                "pgrep", "-f", "Xvnc :99",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await result.wait()
            return result.returncode == 0
        except Exception as e:
            logger.debug(f"VNC check failed: {e}")
            return False
    
    async def _start_vnc_server(self) -> bool:
        """Start VNC server using starter.sh"""
        try:
            script_path = self.config.scripts_dir / "starter.sh"
            if not script_path.exists():
                logger.error(f"❌ Starter script not found: {script_path}")
                return False
            
            logger.info("🔄 Starting VNC server...")
            process = await asyncio.create_subprocess_exec(
                str(script_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await asyncio.wait_for(process.wait(), timeout=30)
            
            # Wait a moment for VNC to stabilize
            await asyncio.sleep(3)
            
            # Verify VNC is running
            if await self._check_vnc_server():
                logger.info("✅ VNC server started successfully")
                return True
            else:
                logger.error("❌ VNC server failed to start")
                return False
                
        except asyncio.TimeoutError:
            logger.warning("⏰ VNC startup timed out, checking if usable...")
            return await self._check_vnc_server()
        except Exception as e:
            logger.error(f"❌ Error starting VNC server: {e}")
            return False
    
    async def _initialize_workers(self) -> bool:
        """Initialize Perplexity workers using opner.sh"""
        try:
            # Check if Firefox is already running
            firefox_check = await asyncio.create_subprocess_exec(
                "pgrep", "-f", "firefox",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await firefox_check.wait()
            
            if firefox_check.returncode == 0:
                logger.info("✅ Firefox already running, workers ready")
                for worker_id in self.workers:
                    self.worker_status[worker_id] = 'ready'
                return True
            
            # Start Firefox with Perplexity tabs
            script_path = self.config.scripts_dir / "opner.sh"
            if not script_path.exists():
                logger.error(f"❌ Opener script not found: {script_path}")
                return False
            
            logger.info("🌐 Initializing Perplexity workers...")
            process = await asyncio.create_subprocess_exec(
                str(script_path),
                env={**os.environ, "DISPLAY": self.config.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await asyncio.wait_for(process.wait(), timeout=45)
            
            # Mark all workers as ready
            for worker_id in self.workers:
                self.worker_status[worker_id] = 'ready'
            
            logger.info("✅ All 5 Perplexity workers initialized")
            return True
            
        except asyncio.TimeoutError:
            logger.warning("⏰ Worker initialization timed out")
            # Still mark as ready in case it worked
            for worker_id in self.workers:
                self.worker_status[worker_id] = 'ready'
            return True
        except Exception as e:
            logger.error(f"❌ Error initializing workers: {e}")
            return False
    
    async def send_prompt(self, worker_id: int, prompt: str) -> bool:
        """Send prompt to specific worker"""
        async with self._worker_lock:
            if worker_id not in self.workers:
                logger.error(f"❌ Invalid worker ID: {worker_id}")
                return False
            
            if self.worker_status[worker_id] != 'ready':
                logger.warning(f"⚠️ Worker {worker_id} not ready, status: {self.worker_status[worker_id]}")
            
            try:
                self.worker_status[worker_id] = 'working'
                
                script_path = self.config.scripts_dir / "worker_prompter_v2.sh"
                if not script_path.exists():
                    logger.error(f"❌ Worker prompter script not found: {script_path}")
                    return False
                
                logger.info(f"📤 Sending prompt to Worker {worker_id} ({len(prompt)} chars)")
                
                process = await asyncio.create_subprocess_exec(
                    str(script_path), str(worker_id), prompt,
                    env={**os.environ, "DISPLAY": self.config.display},
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                await asyncio.wait_for(process.wait(), timeout=30)
                
                self.worker_status[worker_id] = 'processing'
                self.last_activity = datetime.now()
                
                logger.info(f"✅ Prompt sent to Worker {worker_id}")
                return True
                
            except Exception as e:
                logger.error(f"❌ Error sending prompt to Worker {worker_id}: {e}")
                self.worker_status[worker_id] = 'error'
                return False
    
    async def get_response(self, worker_id: int) -> Optional[str]:
        """Get response from specific worker using enhanced extraction"""
        if worker_id not in self.workers:
            logger.error(f"❌ Invalid worker ID: {worker_id}")
            return None
        
        searcher_name = self.workers[worker_id]
        logger.info(f"📥 Getting response from {searcher_name} (Worker {worker_id})")
        
        try:
            # Clear clipboard
            pyperclip.copy("")
            await asyncio.sleep(0.5)
            
            # Activate Firefox and switch to worker tab
            await self._activate_worker_tab(worker_id)
            
            # Use search-based method to find content
            await self._position_at_content(worker_id)
            
            # Select all and copy
            await self._copy_content()
            
            # Get response from clipboard
            response = pyperclip.paste()
            
            if response and len(response.strip()) > 10:
                self.worker_status[worker_id] = 'ready'
                logger.info(f"✅ Response received from Worker {worker_id} ({len(response)} chars)")
                return response
            else:
                logger.warning(f"⚠️ Empty response from Worker {worker_id}")
                self.worker_status[worker_id] = 'ready'
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting response from Worker {worker_id}: {e}")
            self.worker_status[worker_id] = 'error'
            return None
    
    async def _activate_worker_tab(self, worker_id: int):
        """Activate Firefox and switch to worker tab"""
        # Find and activate Firefox window
        process = await asyncio.create_subprocess_exec(
            "xdotool", "search", "--class", "firefox",
            env={**os.environ, "DISPLAY": self.config.display},
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.wait()
        
        if process.returncode == 0:
            # Activate Firefox
            await asyncio.create_subprocess_exec(
                "xdotool", "search", "--class", "firefox", "windowactivate",
                env={**os.environ, "DISPLAY": self.config.display}
            )
            await asyncio.sleep(0.5)
        
        # Switch to worker tab
        await asyncio.create_subprocess_exec(
            "xdotool", "key", f"alt+{worker_id}",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
    
    async def _position_at_content(self, worker_id: int):
        """Position cursor at content area using search"""
        # Open find dialog
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "ctrl+f",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
        
        # Search for searcher to position at content
        await asyncio.create_subprocess_exec(
            "xdotool", "type", f"searcher{worker_id}",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
        
        # Press Enter to find
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "Return",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
        
        # Close find dialog
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "Escape",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
    
    async def _copy_content(self):
        """Select all content and copy to clipboard"""
        # Select all
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "ctrl+a",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
        
        # Copy to clipboard
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "ctrl+c",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(2)  # Wait for clipboard
    
    async def get_next_available_worker(self) -> Optional[int]:
        """Get next available worker ID"""
        for worker_id, status in self.worker_status.items():
            if status in ['ready', 'idle']:
                return worker_id
        return None
    
    async def get_status(self) -> Dict:
        """Get VNC system status"""
        active_workers = sum(1 for status in self.worker_status.values() 
                           if status in ['ready', 'working', 'processing'])
        
        return {
            "vnc_running": self.vnc_running,
            "workers_initialized": self.workers_initialized,
            "active_workers": active_workers,
            "worker_status": self.worker_status.copy(),
            "last_activity": self.last_activity
        }
    
    async def reset(self) -> bool:
        """Reset VNC environment"""
        logger.info("🔄 Resetting VNC environment...")
        try:
            # Reset worker status
            for worker_id in self.workers:
                self.worker_status[worker_id] = 'idle'
            
            # Re-initialize
            return await self.initialize()
        except Exception as e:
            logger.error(f"❌ Reset failed: {e}")
            return False