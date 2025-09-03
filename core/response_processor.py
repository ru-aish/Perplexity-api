"""
Response Processor with Sliding Window Management
"""
import asyncio
import aiofiles
import json
import re
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from .config import config
from .api_models import SlidingWindowState


logger = logging.getLogger(__name__)


class ResponseProcessor:
    """Manages response processing and sliding window logic"""
    
    def __init__(self):
        self.config = config
        self.state_file = self.config.temp_dir / "sliding_window_state.json"
        self.current_response_file = self.config.temp_dir / "current_response.md"
        self.last_response_file = self.config.temp_dir / "last_response.md"
        self._state_lock = asyncio.Lock()
        
        # Initialize directories
        self.config.ensure_directories()
    
    async def process_response(self, raw_response: str, is_first: bool = None) -> str:
        """Process response with sliding window logic"""
        async with self._state_lock:
            # Clean the response
            cleaned_response = await self._clean_perplexity_response(raw_response)
            
            # Load current state
            state = await self._load_state()
            
            # Determine if this is the first response
            if is_first is None:
                is_first = state.response_count == 0
            
            if is_first:
                logger.info("📝 Processing first response")
                final_response = cleaned_response
                state.current_response = cleaned_response
                state.response_count = 1
            else:
                logger.info("🔄 Processing subsequent response - applying sliding window")
                
                # Load last response for comparison
                last_response = state.current_response or await self._load_last_response()
                
                # Compare responses and decide which to keep
                final_response = await self._compare_and_select_response(
                    last_response, cleaned_response
                )
                
                # Slide the window
                await self._slide_window(state.current_response, cleaned_response)
                
                state.last_response = state.current_response
                state.current_response = cleaned_response
                state.response_count += 1
            
            # Update state
            state.last_updated = datetime.now()
            await self._save_state(state)
            
            # Save current response
            await self._save_current_response(final_response)
            
            logger.info(f"✅ Response processed - returning {len(final_response)} chars")
            return final_response
    
    async def _clean_perplexity_response(self, raw_response: str) -> str:
        """Clean Perplexity response removing UI elements and noise"""
        if not raw_response:
            return ""
        
        content = raw_response
        
        # Remove common Perplexity UI elements
        noise_patterns = [
            r'Perplexity.*?(?=\n|\r|$)',
            r'Search.*?(?=\n|\r|$)',
            r'Related.*?(?=\n|\r|$)',
            r'Sources.*?(?=\n|\r|$)',
            r'Citations.*?(?=\n|\r|$)',
            r'References.*?(?=\n|\r|$)',
            r'searcher\d+.*?(?=\n|\r|$)',
            r'gpt5.*?(?=\n|\r|$)',
            r'incognito.*?(?=\n|\r|$)',
            r'https://www\.perplexity\.ai.*?(?=\n|\r|$)',
        ]
        
        for pattern in noise_patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE | re.MULTILINE)
        
        # Remove multiple consecutive newlines
        content = re.sub(r'\n{3,}', '\n\n', content)
        
        # Remove leading/trailing whitespace
        content = content.strip()
        
        # Extract main content if it's structured
        content = await self._extract_main_content(content)
        
        return content
    
    async def _extract_main_content(self, content: str) -> str:
        """Extract main response content from cleaned text"""
        # Look for common response patterns
        lines = content.split('\n')
        cleaned_lines = []
        
        skip_patterns = [
            r'^https?://',
            r'^\d+\.',  # Numbered lists at start
            r'^[-*•]\s*$',  # Empty bullet points
            r'^#+\s*$',  # Empty headers
            r'^\s*$'  # Empty lines
        ]
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Skip lines matching noise patterns
            should_skip = False
            for pattern in skip_patterns:
                if re.match(pattern, line):
                    should_skip = True
                    break
            
            if not should_skip and len(line) > 3:  # Minimum content length
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    async def _compare_and_select_response(self, last_response: str, new_response: str) -> str:
        """Compare responses and select the better one"""
        if not last_response:
            return new_response
        
        if not new_response:
            return last_response
        
        # Simple quality metrics
        last_score = self._calculate_response_score(last_response)
        new_score = self._calculate_response_score(new_response)
        
        logger.info(f"📊 Response comparison - Last: {last_score}, New: {new_score}")
        
        # Return the higher scoring response
        if new_score > last_score:
            logger.info("🆕 New response selected (higher score)")
            return new_response
        else:
            logger.info("📚 Last response selected (higher score)")
            return last_response
    
    def _calculate_response_score(self, response: str) -> float:
        """Calculate response quality score"""
        if not response:
            return 0.0
        
        score = 0.0
        
        # Length factor (longer is generally better, up to a point)
        length = len(response)
        if length > 100:
            score += min(length / 1000, 5.0)  # Max 5 points for length
        
        # Content quality indicators
        quality_indicators = [
            r'\b(because|therefore|however|moreover|furthermore)\b',  # Reasoning words
            r'\b(example|specifically|particularly|notably)\b',  # Specificity
            r'\b(research|study|analysis|data|evidence)\b',  # Authority
            r'\d+%|\$\d+|\d+ years?|\d+ months?',  # Specific numbers/data
        ]
        
        for pattern in quality_indicators:
            matches = len(re.findall(pattern, response, re.IGNORECASE))
            score += matches * 0.5
        
        # Penalty for very short responses
        if length < 50:
            score *= 0.5
        
        # Penalty for repetitive content
        words = response.lower().split()
        if len(words) > 10:
            unique_words = len(set(words))
            repetition_ratio = unique_words / len(words)
            score *= repetition_ratio
        
        return score
    
    async def _slide_window(self, current: Optional[str], new: str):
        """Implement sliding window - delete old, keep new"""
        try:
            # Save current as last (if exists)
            if current:
                await self._save_last_response(current)
            
            # Remove any older files
            await self._cleanup_old_responses()
            
            logger.info("🔄 Sliding window updated")
        except Exception as e:
            logger.error(f"❌ Error sliding window: {e}")
    
    async def _load_state(self) -> SlidingWindowState:
        """Load sliding window state from file"""
        try:
            if self.state_file.exists():
                async with aiofiles.open(self.state_file, 'r') as f:
                    data = json.loads(await f.read())
                    return SlidingWindowState(**data)
        except Exception as e:
            logger.debug(f"Could not load state: {e}")
        
        return SlidingWindowState()
    
    async def _save_state(self, state: SlidingWindowState):
        """Save sliding window state to file"""
        try:
            # Convert datetime to ISO string for JSON serialization
            state_dict = state.dict()
            if state_dict.get('last_updated'):
                state_dict['last_updated'] = state.last_updated.isoformat()
            
            async with aiofiles.open(self.state_file, 'w') as f:
                await f.write(json.dumps(state_dict, indent=2))
        except Exception as e:
            logger.error(f"❌ Error saving state: {e}")
    
    async def _save_current_response(self, response: str):
        """Save current response to file"""
        try:
            async with aiofiles.open(self.current_response_file, 'w') as f:
                await f.write(response)
        except Exception as e:
            logger.error(f"❌ Error saving current response: {e}")
    
    async def _save_last_response(self, response: str):
        """Save last response to file"""
        try:
            async with aiofiles.open(self.last_response_file, 'w') as f:
                await f.write(response)
        except Exception as e:
            logger.error(f"❌ Error saving last response: {e}")
    
    async def _load_last_response(self) -> Optional[str]:
        """Load last response from file"""
        try:
            if self.last_response_file.exists():
                async with aiofiles.open(self.last_response_file, 'r') as f:
                    return await f.read()
        except Exception as e:
            logger.debug(f"Could not load last response: {e}")
        return None
    
    async def _cleanup_old_responses(self):
        """Clean up old response files"""
        try:
            # Remove response files older than max storage limit
            worker_responses_dir = self.config.temp_dir / "worker_responses"
            if worker_responses_dir.exists():
                response_files = list(worker_responses_dir.glob("*.md"))
                
                # Sort by modification time
                response_files.sort(key=lambda x: x.stat().st_mtime)
                
                # Keep only the most recent files
                max_files = self.config.max_responses_stored * 5  # 5 workers
                if len(response_files) > max_files:
                    for old_file in response_files[:-max_files]:
                        old_file.unlink()
                        logger.debug(f"🗑️ Cleaned up old response: {old_file.name}")
        
        except Exception as e:
            logger.error(f"❌ Error during cleanup: {e}")
    
    async def get_current_response(self) -> Optional[str]:
        """Get current response"""
        try:
            if self.current_response_file.exists():
                async with aiofiles.open(self.current_response_file, 'r') as f:
                    return await f.read()
        except Exception as e:
            logger.error(f"❌ Error loading current response: {e}")
        return None
    
    async def reset(self):
        """Reset sliding window state"""
        try:
            # Remove state files
            if self.state_file.exists():
                self.state_file.unlink()
            if self.current_response_file.exists():
                self.current_response_file.unlink()
            if self.last_response_file.exists():
                self.last_response_file.unlink()
            
            # Clean up worker responses
            await self._cleanup_old_responses()
            
            logger.info("🔄 Response processor reset")
        except Exception as e:
            logger.error(f"❌ Error resetting response processor: {e}")