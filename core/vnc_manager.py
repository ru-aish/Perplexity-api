"""
VNC Manager for Perplexity Automation
"""
import asyncio
import os
import subprocess
import time
import logging
import pyperclip
import re
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime

from .config import config
from .api_models import WorkerRequest, WorkerResponse
from .vnc_response_detector import VNCResponseDetector


logger = logging.getLogger(__name__)


class VNCManager:
    """Manages VNC environment and Perplexity workers"""
    
    def __init__(self):
        self.config = config
        # Use only 1 worker instead of 5
        self.workers = {1: 'Searcher1'}
        self.worker_status = {1: 'idle'}
        self.vnc_running = False
        self.workers_initialized = False
        self.last_activity = None
        self._worker_lock = asyncio.Lock()
        
        # Initialize VNC response detector
        self.response_detector = VNCResponseDetector(display=self.config.display)
        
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
            
            # Start Firefox with single Perplexity tab
            script_path = self.config.scripts_dir / "single_worker_opener.sh"
            if not script_path.exists():
                logger.error(f"❌ Single worker opener script not found: {script_path}")
                return False
            
            logger.info("🌐 Initializing single Perplexity worker...")
            process = await asyncio.create_subprocess_exec(
                str(script_path),
                env={**os.environ, "DISPLAY": self.config.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await asyncio.wait_for(process.wait(), timeout=45)
            
            # Mark worker as ready
            self.worker_status[1] = 'ready'
            
            logger.info("✅ Single Perplexity worker (Searcher1) initialized")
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
        """Get response from specific worker and save to temp file"""
        if worker_id not in self.workers:
            logger.error(f"❌ Invalid worker ID: {worker_id}")
            return None
        
        searcher_name = self.workers[worker_id]
        logger.info(f"📥 Getting response from {searcher_name} (Worker {worker_id})")
        
        try:
            # Create temp directory if it doesn't exist
            temp_dir = Path(config.temp_dir)
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Clear clipboard on VNC display
            await asyncio.create_subprocess_exec(
                "xclip", "-i", "/dev/null",
                env={**os.environ, "DISPLAY": self.config.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await asyncio.sleep(0.5)
            
            # Activate Firefox and switch to worker tab
            await self._activate_worker_tab(worker_id)
            
            # Use search-based method to find content
            await self._position_at_content(worker_id)
            
            # Select all and copy
            await self._copy_content()
            
            # Get response from clipboard using xclip on VNC display
            process = await asyncio.create_subprocess_exec(
                "xclip", "-o", "-selection", "clipboard",
                env={**os.environ, "DISPLAY": self.config.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            response = stdout.decode('utf-8', errors='ignore')
            
            if response and len(response.strip()) > 10:
                # Save response to MD file (following AutoEmail v6 pattern)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]  # Include milliseconds
                response_file = temp_dir / f"searcher{worker_id}-{timestamp}.md"
                
                with open(response_file, 'w', encoding='utf-8') as f:
                    f.write(response)
                
                self.worker_status[worker_id] = 'ready'
                logger.info(f"✅ Response saved to: {response_file} ({len(response)} chars)")
                logger.info(f"✅ Response received from Worker {worker_id}")
                return response  # Return content, file is saved for processing
            else:
                logger.warning(f"⚠️ No valid response from Worker {worker_id}")
                self.worker_status[worker_id] = 'ready'
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting response from Worker {worker_id}: {e}")
            self.worker_status[worker_id] = 'ready'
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
        """Position cursor at the latest response content - NO MOUSE CLICKING"""
        # First, try to scroll to the bottom to see the latest response
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "End",
            env={**os.environ, "DISPLAY": self.config.display}
        )
        await asyncio.sleep(0.5)
        
        # Use Ctrl+End to go to the very end of the content (no mouse clicking)
        await asyncio.create_subprocess_exec(
            "xdotool", "key", "ctrl+End",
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
    
    async def process_query(self, query: str) -> 'WorkerResponse':
        """Process a query using available worker"""
        try:
            # Get available worker
            worker_id = await self.get_next_available_worker()
            if not worker_id:
                return WorkerResponse(
                    worker_id=0,
                    status="failed",
                    error="No available workers",
                    timestamp=datetime.now().isoformat()
                )
            
            # Mark worker as working
            self.worker_status[worker_id] = 'working'
            
            # Send prompt to worker
            if not await self.send_prompt(worker_id, query):
                self.worker_status[worker_id] = 'ready'
                return WorkerResponse(
                    worker_id=worker_id,
                    status="failed",
                    error=f"Failed to send prompt to worker {worker_id}",
                    timestamp=datetime.now().isoformat()
                )
            
            # Get response from worker
            response = await self.get_response(worker_id)
            if not response:
                self.worker_status[worker_id] = 'ready'
                return WorkerResponse(
                    worker_id=worker_id,
                    status="failed",
                    error=f"No response from worker {worker_id}",
                    timestamp=datetime.now().isoformat()
                )
            
            # Mark worker as ready again
            self.worker_status[worker_id] = 'ready'
            self.last_activity = datetime.now()
            
            return WorkerResponse(
                worker_id=worker_id,
                status="success",
                response=response,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"❌ Error processing query: {e}")
            return WorkerResponse(
                worker_id=0,
                status="failed",
                error=str(e),
                timestamp=datetime.now().isoformat()
            )
    
    async def process_query_with_download(self, query: str) -> 'WorkerResponse':
        """Process a query using download method with VNC color detection"""
        try:
            # Get available worker
            worker_id = await self.get_next_available_worker()
            if not worker_id:
                return WorkerResponse(
                    worker_id=0,
                    status="failed",
                    error="No available workers",
                    timestamp=datetime.now().isoformat()
                )
            
            # Mark worker as working
            self.worker_status[worker_id] = 'working'
            
            # Send prompt to worker
            if not await self.send_prompt(worker_id, query):
                self.worker_status[worker_id] = 'ready'
                return WorkerResponse(
                    worker_id=worker_id,
                    status="failed",
                    error=f"Failed to send prompt to worker {worker_id}",
                    timestamp=datetime.now().isoformat()
                )
            
            # Wait initial delay before starting color detection
            logger.info(f"⏰ Waiting {self.config.initial_wait_before_detection} seconds before starting color detection...")
            await asyncio.sleep(self.config.initial_wait_before_detection)
            
            # Start VNC color detection for response completion
            logger.info("🔍 Starting VNC color detection for response completion...")
            detection_timeout = self.config.color_detection_timeout
            
            completion_detected = await self.response_detector.wait_for_response_completion(
                timeout=detection_timeout
            )
            
            if completion_detected:
                logger.info("✅ VNC detection triggered - response completion detected!")
                # Get response using download method
                response = await self.get_response_with_download(worker_id)
            else:
                logger.warning("⏰ VNC detection timeout - falling back to download method")
                # Use download method regardless
                response = await self.get_response_with_download(worker_id)
                
            if not response:
                self.worker_status[worker_id] = 'ready'
                return WorkerResponse(
                    worker_id=worker_id,
                    status="failed",
                    error=f"No response from worker {worker_id}",
                    timestamp=datetime.now().isoformat()
                )
            
            # Mark worker as ready again
            self.worker_status[worker_id] = 'ready'
            self.last_activity = datetime.now()
            
            return WorkerResponse(
                worker_id=worker_id,
                status="success",
                response=response,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"❌ Error processing query with download: {e}")
            return WorkerResponse(
                worker_id=0,
                status="failed",
                error=str(e),
                timestamp=datetime.now().isoformat()
            )
    
    async def get_response_with_download(self, worker_id: int) -> Optional[str]:
        """Get response using download.sh script with proper file detection"""
        if worker_id not in self.workers:
            logger.error(f"❌ Invalid worker ID: {worker_id}")
            return None
        
        searcher_name = self.workers[worker_id]
        logger.info(f"⬇️ Getting response via download.sh from {searcher_name} (Worker {worker_id})")
        
        try:
            # Create temp directory if it doesn't exist
            temp_dir = Path(config.temp_dir)
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Get list of existing files BEFORE download
            existing_files = set()
            if temp_dir.exists():
                existing_files = {f.name for f in temp_dir.iterdir() if f.is_file()}
            
            logger.info(f"📁 Found {len(existing_files)} existing files before download")
            
            # Use download.sh script to download markdown content
            script_path = self.config.scripts_dir / "single_worker_download.sh"
            if not script_path.exists():
                logger.error(f"❌ Single worker download script not found: {script_path}")
                return None
            
            logger.info(f"🔽 Running single_worker_download.sh for {searcher_name}")
            process = await asyncio.create_subprocess_exec(
                str(script_path), searcher_name,
                env={**os.environ, "DISPLAY": self.config.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)
            
            # Log script output for debugging
            if stdout:
                logger.info(f"📝 Download script output: {stdout.decode('utf-8').strip()}")
            if stderr:
                logger.warning(f"⚠️ Download script stderr: {stderr.decode('utf-8').strip()}")
            
            # Wait a moment for file system to update
            await asyncio.sleep(2)
            
            # Find NEW files created after download
            current_files = set()
            if temp_dir.exists():
                current_files = {f.name for f in temp_dir.iterdir() if f.is_file()}
            
            new_files = current_files - existing_files
            logger.info(f"🆕 Found {len(new_files)} new files after download")
            
            if new_files:
                logger.info(f"📄 New files: {list(new_files)}")
                
                # Filter for markdown files and get the most recent one
                new_md_files = [temp_dir / f for f in new_files if f.endswith('.md')]
                
                if new_md_files:
                    # Use the most recent new markdown file
                    latest_new_file = max(new_md_files, key=lambda f: f.stat().st_mtime)
                    logger.info(f"📋 Using new file: {latest_new_file.name}")
                else:
                    # If no new .md files, try to use the newest file regardless of extension
                    latest_new_file = temp_dir / max(new_files, key=lambda f: (temp_dir / f).stat().st_mtime)
                    logger.info(f"📋 Using newest new file (non-md): {latest_new_file.name}")
            else:
                # Fallback: no new files detected, use most recent .md file
                logger.warning("⚠️ No new files detected, falling back to most recent .md file")
                md_files = list(temp_dir.glob("*.md"))
                if not md_files:
                    logger.warning(f"⚠️ No markdown files found in {temp_dir}")
                    self.worker_status[worker_id] = 'ready'
                    return None
                
                # Get the most recent file (by modification time)
                latest_new_file = max(md_files, key=lambda f: f.stat().st_mtime)
                logger.info(f"📋 Fallback to most recent file: {latest_new_file.name}")
            
            # Read file content
            with open(latest_new_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"📖 Read {len(content)} characters from {latest_new_file.name}")
            
            # Extract the final answer from content
            if latest_new_file.suffix == '.md':
                # Process as markdown
                response = await self._extract_final_answer_from_markdown(content)
            else:
                # Use content as-is if not markdown
                response = content.strip()
            
            if response and len(response.strip()) > 10:
                # Save processed response to new MD file with timestamp
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
                processed_file = temp_dir / f"searcher{worker_id}-{timestamp}.md"
                
                with open(processed_file, 'w', encoding='utf-8') as f:
                    f.write(response)
                
                self.worker_status[worker_id] = 'ready'
                logger.info(f"✅ Response extracted and saved to: {processed_file.name} ({len(response)} chars)")
                return response
            else:
                logger.warning(f"⚠️ No valid response extracted from {latest_new_file.name}")
                self.worker_status[worker_id] = 'ready'
                return None
                
        except Exception as e:
            logger.error(f"❌ Error downloading response from Worker {worker_id}: {e}")
            self.worker_status[worker_id] = 'ready'
            return None
        
        searcher_name = self.workers[worker_id]
        logger.info(f"⬇️ Getting response via download.sh from {searcher_name} (Worker {worker_id})")
        
        try:
            # Create temp directory if it doesn't exist
            temp_dir = Path(config.temp_dir)
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Use download.sh script to download markdown content
            script_path = self.config.scripts_dir / "single_worker_download.sh"
            if not script_path.exists():
                logger.error(f"❌ Single worker download script not found: {script_path}")
                return None
            
            logger.info(f"🔽 Running single_worker_download.sh for {searcher_name}")
            process = await asyncio.create_subprocess_exec(
                str(script_path), searcher_name,
                env={**os.environ, "DISPLAY": self.config.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await asyncio.wait_for(process.wait(), timeout=30)
            
            # Find the downloaded markdown file in temp directory
            # Look for the latest .md file that matches our expected pattern
            md_files = list(temp_dir.glob("*.md"))
            if not md_files:
                logger.warning(f"⚠️ No markdown files found in {temp_dir}")
                self.worker_status[worker_id] = 'ready'
                return None
            
            # Get the most recent file (by modification time)
            latest_md_file = max(md_files, key=lambda f: f.stat().st_mtime)
            
            # Read markdown content
            with open(latest_md_file, 'r', encoding='utf-8') as f:
                md_content = f.read()
            
            # Extract the final answer from markdown content
            response = await self._extract_final_answer_from_markdown(md_content)
            
            if response and len(response.strip()) > 10:
                # Save processed response to new MD file with timestamp
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
                processed_file = temp_dir / f"searcher{worker_id}-{timestamp}.md"
                
                with open(processed_file, 'w', encoding='utf-8') as f:
                    f.write(response)
                
                self.worker_status[worker_id] = 'ready'
                logger.info(f"✅ Response extracted and saved to: {processed_file} ({len(response)} chars)")
                return response
            else:
                logger.warning(f"⚠️ No valid response extracted from {latest_md_file}")
                self.worker_status[worker_id] = 'ready'
                return None
                
        except Exception as e:
            logger.error(f"❌ Error downloading response from Worker {worker_id}: {e}")
            self.worker_status[worker_id] = 'ready'
            return None
    
    async def _extract_final_answer_from_markdown(self, md_content: str) -> Optional[str]:
        """Extract the LATEST answer from markdown content based on the user's question"""
        try:
            lines = md_content.split('\n')
            answer_sections = []
            current_answer = []
            in_answer_section = False
            current_question = ""
            
            # Find all "# Answer (GPT-5):" sections with their preceding questions
            for i, line in enumerate(lines):
                line_stripped = line.strip()
                
                # Track questions that appear before answers
                if line_stripped.startswith("# /") or (line_stripped.endswith("?") and len(line_stripped) > 5):
                    current_question = line_stripped.replace("# /", "").replace("/", "").strip()
                
                # Start of an answer section
                if line_stripped.startswith("# Answer (GPT-5):"):
                    # Save previous answer section if we were in one
                    if in_answer_section and current_answer:
                        answer_sections.append({
                            'question': current_question,
                            'answer': '\n'.join(current_answer).strip(),
                            'position': i
                        })
                    
                    # Start new answer section
                    in_answer_section = True
                    current_answer = []
                    
                    # Get the actual answer content (after the colon)
                    answer_text = line_stripped.replace("# Answer (GPT-5):", "").strip()
                    if answer_text:
                        current_answer.append(answer_text)
                    
                # End of answer section ONLY at major delimiters (not ## subsections)
                elif in_answer_section and (
                    line_stripped.startswith("# Citations:") or
                    line_stripped == "---" or
                    (line_stripped.startswith("# /") and not line_stripped.startswith("# Answer")) or  # Next question
                    (line_stripped.startswith("# ") and "Answer" in line_stripped and i > 0)  # Next answer section
                ):
                    # Save current answer section
                    if current_answer:
                        answer_sections.append({
                            'question': current_question,
                            'answer': '\n'.join(current_answer).strip(),
                            'position': i
                        })
                    in_answer_section = False
                    current_answer = []
                    
                # Continue collecting answer content (including ## subsections)
                elif in_answer_section:
                    # Skip citation link lines and noise patterns
                    if not (line_stripped.startswith('[') and '](' in line_stripped and line_stripped.endswith(')')): 
                        # Include subsection headers and all content within answer
                        if line_stripped:  # Only non-empty lines
                            current_answer.append(line_stripped)
            
            # Handle last answer section if file ends without clear delimiter
            if in_answer_section and current_answer:
                answer_sections.append({
                    'question': current_question,
                    'answer': '\n'.join(current_answer).strip(),
                    'position': len(lines)
                })
            
            if answer_sections:
                # Sort by position to get the latest answer
                answer_sections.sort(key=lambda x: x['position'], reverse=True)
                
                # Get the most recent answer
                latest_answer_section = answer_sections[0]
                final_answer = latest_answer_section['answer']
                
                logger.info(f"✅ Extracted latest answer for question: '{latest_answer_section['question']}'")
                logger.info(f"✅ Answer length: {len(final_answer)} characters")
                
                # Clean up the answer further
                final_answer = self._clean_answer_text(final_answer)
                
                return final_answer
            else:
                logger.warning("⚠️ No answer sections found in markdown content")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error extracting answer from markdown: {e}")
            return None
    
    def _clean_answer_text(self, answer_text: str) -> str:
        """Clean up the extracted answer text while preserving structure"""
        lines = answer_text.split('\n')
        clean_lines = []
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines
            if not line:
                continue
                
            # Skip navigation elements and noise patterns
            if any(noise in line.lower() for noise in [
                'words |', 'characters', 'drop your files', 'browser redirect',
                'upsc', 'install', 'home', 'discover', 'account'
            ]):
                continue
                
            # Skip standalone citation numbers [1], [2], etc. but keep citation URLs
            if re.match(r'^\[\d+\]$', line):
                continue
                
            # Skip repeated questions starting with /
            if line.startswith('/') and line.endswith('?'):
                continue
                
            # Skip very short noise lines (but keep short meaningful content)
            if len(line) < 3:
                continue
                
            clean_lines.append(line)
        
        # Join clean lines back with newlines to preserve structure
        cleaned = '\n'.join(clean_lines).strip()
        
        # Remove inline citation numbers but keep the structure
        cleaned = re.sub(r'\[\d+\]', '', cleaned)
        
        # Normalize excessive whitespace but preserve line breaks
        cleaned = re.sub(r'\n\s*\n\s*\n+', '\n\n', cleaned)  # Max 2 consecutive newlines
        cleaned = re.sub(r'[ \t]+', ' ', cleaned)  # Normalize spaces and tabs
        
        return cleaned
    
    async def get_status(self) -> dict:
        """Get VNC system status"""
        active_workers = sum(1 for status in self.worker_status.values() 
                           if status in ['ready', 'working', 'processing'])
        
        return {
            "vnc_running": self.vnc_running,
            "workers_initialized": self.workers_initialized,
            "active_workers": active_workers,
            "worker_status": self.worker_status.copy(),
            "last_activity": self.last_activity.isoformat() if self.last_activity else None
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
    
    async def cleanup(self) -> bool:
        """Clean up VNC environment and all processes"""
        logger.info("🧹 Cleaning up VNC environment...")
        
        try:
            # Stop VNC response detector
            if hasattr(self, 'response_detector'):
                await self.response_detector.stop_monitoring()
            
            # Kill all browser processes
            browser_commands = [
                ["pkill", "-f", "firefox.*perplexity"],
                ["pkill", "-f", "chromium.*perplexity"],
                ["pkill", "-f", "chrome.*perplexity"]
            ]
            
            for cmd in browser_commands:
                try:
                    await asyncio.create_subprocess_exec(*cmd, 
                        stdout=asyncio.subprocess.DEVNULL,
                        stderr=asyncio.subprocess.DEVNULL)
                    await asyncio.sleep(0.5)
                except Exception:
                    pass  # Ignore if process doesn't exist
            
            # Kill VNC server processes
            vnc_commands = [
                ["pkill", "-f", f"Xvfb.*{self.config.display}"],
                ["pkill", "-f", f"x11vnc.*{self.config.display}"]
            ]
            
            for cmd in vnc_commands:
                try:
                    await asyncio.create_subprocess_exec(*cmd,
                        stdout=asyncio.subprocess.DEVNULL,
                        stderr=asyncio.subprocess.DEVNULL)
                    await asyncio.sleep(0.5)
                except Exception:
                    pass  # Ignore if process doesn't exist
            
            # Clean up temporary files
            temp_files = [
                f"/tmp/.X{self.config.display.replace(':', '')}-lock",
                "/tmp/vnc_starter.pid",
                "/tmp/vnc_workers.pid"
            ]
            
            for temp_file in temp_files:
                try:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                except Exception:
                    pass  # Ignore if file doesn't exist
            
            # Reset status
            self.vnc_running = False
            self.workers_initialized = False
            for worker_id in self.workers:
                self.worker_status[worker_id] = 'idle'
            
            logger.info("✅ VNC cleanup completed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")
            return False