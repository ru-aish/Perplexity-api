"""
Response Processor with Sliding Window Management
"""
import asyncio
import aiofiles
import json
import re
import logging
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

# Add project root to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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
                
                state.previous_response = state.current_response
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
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get response processor statistics"""
        try:
            temp_files = list(self.temp_dir.glob("response_*.md"))
            
            return {
                "total_responses_processed": getattr(self, '_response_count', 0),
                "temp_files_count": len(temp_files),
                "window_size": self.window_size,
                "quality_threshold": self.quality_threshold,
                "state_file_exists": self.state_file.exists(),
                "current_response_exists": self.current_response_file.exists(),
                "last_response_exists": self.last_response_file.exists()
            }
        except Exception as e:
            logger.error(f"❌ Error getting stats: {e}")
            return {"error": str(e)}
    
    async def process_md_files(self) -> Optional[str]:
        """Process latest MD files from temp directory (AutoEmail v6 pattern)"""
        try:
            temp_dir = Path(self.config.temp_dir)
            if not temp_dir.exists():
                return None
            
            # Find the most recent MD file
            md_files = list(temp_dir.glob("searcher*.md"))
            if not md_files:
                return None
            
            # Sort by modification time, get the latest
            latest_file = max(md_files, key=lambda p: p.stat().st_mtime)
            
            # Read the content
            async with aiofiles.open(latest_file, 'r', encoding='utf-8') as f:
                content = await f.read()
            
            logger.info(f"📄 Processing MD file: {latest_file.name} ({len(content)} chars)")
            
            # Process through the normal pipeline
            return await self.process_response(content)
            
        except Exception as e:
            logger.error(f"❌ Error processing MD files: {e}")
            return None
    
    async def get_latest_response_from_files(self) -> Optional[str]:
        """Get the latest response from saved MD files"""
        try:
            temp_dir = Path(self.config.temp_dir)
            if not temp_dir.exists():
                return None
            
            # Find all MD files
            md_files = list(temp_dir.glob("searcher*.md"))
            if not md_files:
                return None
            
            # Get the newest file
            latest_file = max(md_files, key=lambda p: p.stat().st_mtime)
            
            # Check if file is recent (within last 5 minutes)
            file_age = datetime.now().timestamp() - latest_file.stat().st_mtime
            if file_age > 300:  # 5 minutes
                logger.warning(f"⚠️ Latest MD file is {file_age:.1f}s old: {latest_file.name}")
                return None
            
            # Read and return content
            async with aiofiles.open(latest_file, 'r', encoding='utf-8') as f:
                content = await f.read()
            
            logger.info(f"📄 Retrieved content from: {latest_file.name}")
            return content
            
        except Exception as e:
            logger.error(f"❌ Error getting latest response: {e}")
            return None
    
    async def process_response_with_extraction(self, raw_response: str, is_first: bool = None) -> str:
        """Process response with pattern extraction for final answers"""
        async with self._state_lock:
            # First apply pattern extraction to get clean final answer
            extracted_answer = await self._extract_final_answer(raw_response)
            
            # If extraction successful, use it; otherwise fall back to normal cleaning
            if extracted_answer:
                logger.info(f"✅ Pattern extraction successful ({len(extracted_answer)} chars)")
                cleaned_response = extracted_answer
            else:
                logger.info("🔄 Pattern extraction failed, using normal cleaning")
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
                
                state.previous_response = state.current_response
                state.current_response = cleaned_response
                state.response_count += 1
            
            # Update state
            state.last_updated = datetime.now()
            await self._save_state(state)
            
            # Save current response
            await self._save_current_response(final_response)
            
            logger.info(f"✅ Response processed with extraction - returning {len(final_response)} chars")
            return final_response
    
    async def _extract_final_answer(self, raw_response: str) -> Optional[str]:
        """Extract final answer using the pattern extraction system"""
        try:
            # Define the extraction patterns (same as extract_final_answers.py)
            answer_patterns = [
                r'# Answer \(GPT-5\):\s*\n(.*?)(?=\n# |---|\n\n# |\Z)',
                r'# /.*?\n\s*# Answer \(GPT-5\):\s*\n(.*?)(?=\n# |---|\n\n# |\Z)',
                r'# Answer:\s*\n(.*?)(?=\n# |---|\n\n# |\Z)',
            ]
            
            # Try each pattern
            for pattern in answer_patterns:
                matches = re.findall(pattern, raw_response, re.DOTALL)
                if matches:
                    # Get the last (most recent) match
                    answer = matches[-1].strip()
                    
                    # Clean the answer
                    cleaned_answer = await self._clean_extracted_answer(answer)
                    
                    if len(cleaned_answer) > 50:  # Substantial answer
                        logger.info(f"🎯 Found final answer with pattern: {pattern[:30]}...")
                        return cleaned_answer
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error in pattern extraction: {e}")
            return None
    
    async def _clean_extracted_answer(self, answer: str) -> str:
        """Clean extracted answer text"""
        cleaned = answer
        
        # Remove citations in square brackets
        cleaned = re.sub(r'\[\d+\]', '', cleaned)
        
        # Remove citation links
        cleaned = re.sub(r'\[(\d+)\]\(.*?\)', '', cleaned)
        
        # Remove excessive whitespace
        cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
        
        # Remove leading/trailing whitespace
        cleaned = cleaned.strip()
        
        # Remove citation sections at the end
        lines = cleaned.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            # Skip lines that are just citations or separators
            if (re.match(r'^\[\d+\]', line) or 
                line.startswith('# Citations:') or
                line == '---' or
                line.startswith('http')):
                continue
            if line:  # Only add non-empty lines
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines).strip()
    
    async def process_response_with_extraction(self, raw_response: str) -> str:
        """Process response using pattern extraction for cleaner answers"""
        try:
            # Try custom Perplexity pattern extraction first
            cleaned_answer = self._extract_perplexity_answer(raw_response)
            
            if cleaned_answer and len(cleaned_answer.strip()) > 10:
                logger.info(f"✅ Custom pattern extraction successful: {len(cleaned_answer)} chars")
                return cleaned_answer.strip()
            
            # Fallback to basic answer extraction using regex patterns
            logger.info("🔄 Using basic regex pattern extraction as fallback")
            
            # Try to extract answer sections using regex
            answer_pattern = r'#\s*Answer\s*\(GPT-[^)]+\):\s*(.*?)(?=\n#|\n\n---|$)'
            matches = re.findall(answer_pattern, raw_response, re.DOTALL | re.IGNORECASE)
            
            if matches:
                # Get the last answer section
                latest_answer = matches[-1].strip()
                
                # Clean the answer
                lines = latest_answer.split('\n')
                clean_lines = []
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith('[') and not line.startswith('http'):
                        clean_lines.append(line)
                
                cleaned_answer = '\n'.join(clean_lines).strip()
                
                if cleaned_answer and len(cleaned_answer) > 10:
                    logger.info(f"✅ Regex pattern extraction successful: {len(cleaned_answer)} chars")
                    return cleaned_answer
            
            logger.warning("⚠️ No patterns matched, falling back to basic processing")
            
            # Fallback to regular processing if extraction fails
            return await self.process_response(raw_response)
            
        except Exception as e:
            logger.error(f"❌ Pattern extraction failed: {e}, falling back to basic processing")
            return await self.process_response(raw_response)
    
    def _extract_perplexity_answer(self, content: str) -> Optional[str]:
        """Extract clean answer from Perplexity response format"""
        lines = content.split('\n')
        answer_lines = []
        in_answer = False
        question_found = False
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Skip navigation and UI elements
            if any(ui_element in line.lower() for ui_element in [
                'home', 'finance', 'travel', 'academic', 'library', 'discover', 
                'spaces', 'account', 'install', 'drop your files', 'searcher'
            ]):
                continue
            
            # Look for question patterns (ending with ?)
            if line.endswith('?') and len(line) > 5 and not line.startswith('/'):
                question_found = True
                continue
            
            # Look for character count lines (e.g., "6 words | 29 characters")
            if 'words |' in line and 'characters' in line:
                continue
                
            # Look for repeated question with slash prefix
            if line.startswith('/') and line.endswith('?'):
                continue
            
            # If we found a question, look for the answer
            if question_found and line and not in_answer:
                # This should be the start of the answer
                if line and not line.startswith(('Related', 'Details', 'What ', 'How ', 'Why ', 'When ')):
                    in_answer = True
                    answer_lines.append(line)
                    continue
            
            # Continue collecting answer lines until we hit sections like "Details" or "Related"
            if in_answer:
                if line.startswith(('Details', 'Related', 'What ', 'How ', 'Why ', 'When ', '/')):
                    break
                if line:  # Only add non-empty lines
                    answer_lines.append(line)
        
        # Clean up and return the answer
        if answer_lines:
            answer = '\n'.join(answer_lines).strip()
            # Remove any remaining noise
            answer = re.sub(r'\[\d+\]', '', answer)  # Remove citations
            answer = re.sub(r'\n{2,}', '\n', answer)  # Normalize whitespace
            return answer
        
        return None