"""
Content Differ for VNC-Perplexity System
Handles differential content extraction between sequential Perplexity responses
"""
import os
import logging
import re
from pathlib import Path
from typing import Optional, Tuple, Dict, List
from datetime import datetime
import difflib

logger = logging.getLogger(__name__)


class ContentDiffer:
    """
    Extracts new content from sequential Perplexity responses by comparing
    conversation history and identifying only the latest answer sections.
    """
    
    def __init__(self, temp_dir: str):
        self.temp_dir = Path(temp_dir)
        self.reference_file = self.temp_dir / "reference.md"
        
    async def process_new_download(self, downloaded_file: Path) -> Optional[str]:
        """
        Process a newly downloaded file against reference, extract only new content
        
        Args:
            downloaded_file: Path to the newly downloaded markdown file
            
        Returns:
            str: Extracted new content (latest answer only)
            None: If extraction fails
        """
        try:
            logger.info(f"🔄 Processing new download: {downloaded_file.name}")
            
            # Read new file content
            if not downloaded_file.exists():
                logger.error(f"❌ Downloaded file not found: {downloaded_file}")
                return None
                
            with open(downloaded_file, 'r', encoding='utf-8') as f:
                new_content = f.read()
            
            # First download - no reference exists
            if not self.reference_file.exists():
                logger.info("📝 First download - extracting full content")
                extracted_content = await self._extract_latest_answer(new_content)
                await self._save_as_reference(new_content)
                await self._cleanup_downloaded_file(downloaded_file)
                return extracted_content
            
            # Subsequent downloads - compare with reference
            with open(self.reference_file, 'r', encoding='utf-8') as f:
                reference_content = f.read()
            
            # Extract only new content
            new_answer = await self._extract_differential_content(
                reference_content, new_content
            )
            
            if new_answer:
                # Update reference with new content
                await self._save_as_reference(new_content)
                await self._cleanup_downloaded_file(downloaded_file)
                logger.info(f"✅ Extracted new answer ({len(new_answer)} chars)")
                return new_answer
            else:
                logger.warning("⚠️ No new content detected")
                await self._cleanup_downloaded_file(downloaded_file)
                return None
                
        except Exception as e:
            logger.error(f"❌ Error processing download: {e}")
            return None
    
    async def _extract_differential_content(self, reference: str, new_content: str) -> Optional[str]:
        """
        Extract only the new content by comparing with reference
        
        Args:
            reference: Previous conversation content
            new_content: New conversation content (includes previous + new)
            
        Returns:
            str: Only the new answer content
        """
        try:
            # Method 1: Find longest common prefix and extract suffix
            common_length = self._find_common_prefix_length(reference, new_content)
            
            if common_length == len(new_content):
                logger.warning("⚠️ No new content - files are identical")
                return None
            
            # Extract the new part
            new_part = new_content[common_length:].strip()
            
            if len(new_part) < 20:  # Too short to be a meaningful answer
                logger.warning(f"⚠️ New content too short ({len(new_part)} chars)")
                return None
            
            # Extract the latest answer section from the new part
            latest_answer = await self._extract_latest_answer(new_part)
            
            # Fallback: if no clear answer found, try extracting from full new content
            if not latest_answer or len(latest_answer) < 50:
                logger.info("🔄 Fallback: extracting latest answer from full content")
                full_answers = await self._extract_all_answers(new_content)
                ref_answers = await self._extract_all_answers(reference)
                
                # Find the newest answer by comparing answer counts
                if len(full_answers) > len(ref_answers):
                    latest_answer = full_answers[-1]  # Get the last (newest) answer
                    logger.info(f"✅ Found new answer via fallback method")
            
            return latest_answer
            
        except Exception as e:
            logger.error(f"❌ Error extracting differential content: {e}")
            return None
    
    def _find_common_prefix_length(self, text1: str, text2: str) -> int:
        """
        Find the length of the common prefix between two texts
        Uses character-by-character comparison for accuracy
        """
        min_length = min(len(text1), len(text2))
        
        for i in range(min_length):
            if text1[i] != text2[i]:
                return i
        
        return min_length
    
    async def _extract_latest_answer(self, content: str) -> Optional[str]:
        """
        Extract the latest/last answer section from content
        Handles both single answers and multiple conversation answers
        """
        try:
            lines = content.split('\n')
            answer_sections = []
            current_answer = []
            in_answer_section = False
            current_question = ""
            
            # Find all "# Answer (GPT-5):" sections
            for i, line in enumerate(lines):
                line_stripped = line.strip()
                
                # Track questions
                if line_stripped.startswith("# /") or (line_stripped.endswith("?") and len(line_stripped) > 5):
                    current_question = line_stripped.replace("# /", "").replace("/", "").strip()
                
                # Start of answer section
                if line_stripped.startswith("# Answer (GPT-5):"):
                    # Save previous answer if exists
                    if in_answer_section and current_answer:
                        answer_sections.append({
                            'question': current_question,
                            'answer': '\n'.join(current_answer).strip(),
                            'position': i
                        })
                    
                    # Start new answer
                    in_answer_section = True
                    current_answer = []
                    
                    # Include content after colon
                    answer_text = line_stripped.replace("# Answer (GPT-5):", "").strip()
                    if answer_text:
                        current_answer.append(answer_text)
                
                # End conditions (only major delimiters, not subsections)
                elif in_answer_section and (
                    line_stripped.startswith("# Citations:") or
                    line_stripped == "---" or
                    (line_stripped.startswith("# /") and not line_stripped.startswith("# Answer")) or
                    (line_stripped.startswith("# ") and "Answer" in line_stripped and i > 0)
                ):
                    if current_answer:
                        answer_sections.append({
                            'question': current_question,
                            'answer': '\n'.join(current_answer).strip(),
                            'position': i
                        })
                    in_answer_section = False
                    current_answer = []
                
                # Continue collecting answer content
                elif in_answer_section:
                    # Skip citation links but keep all other content
                    if not (line_stripped.startswith('[') and '](' in line_stripped and line_stripped.endswith(')')):
                        if line_stripped:
                            current_answer.append(line_stripped)
            
            # Handle last answer if file ends without delimiter
            if in_answer_section and current_answer:
                answer_sections.append({
                    'question': current_question,
                    'answer': '\n'.join(current_answer).strip(),
                    'position': len(lines)
                })
            
            if answer_sections:
                # Return the latest answer (by position)
                latest_section = max(answer_sections, key=lambda x: x['position'])
                cleaned_answer = self._clean_answer_text(latest_section['answer'])
                
                logger.info(f"✅ Extracted latest answer for: '{latest_section['question'][:50]}...'")
                return cleaned_answer
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error extracting latest answer: {e}")
            return None
    
    async def _extract_all_answers(self, content: str) -> List[str]:
        """Extract all answer sections from content for comparison"""
        try:
            lines = content.split('\n')
            answers = []
            current_answer = []
            in_answer_section = False
            
            for line in lines:
                line_stripped = line.strip()
                
                if line_stripped.startswith("# Answer (GPT-5):"):
                    # Save previous answer
                    if in_answer_section and current_answer:
                        answers.append('\n'.join(current_answer).strip())
                    
                    # Start new answer
                    in_answer_section = True
                    current_answer = []
                    answer_text = line_stripped.replace("# Answer (GPT-5):", "").strip()
                    if answer_text:
                        current_answer.append(answer_text)
                
                elif in_answer_section and (
                    line_stripped.startswith("# Citations:") or
                    line_stripped == "---" or
                    (line_stripped.startswith("# /") and not line_stripped.startswith("# Answer")) or
                    (line_stripped.startswith("# ") and "Answer" in line_stripped)
                ):
                    if current_answer:
                        answers.append('\n'.join(current_answer).strip())
                    in_answer_section = False
                    current_answer = []
                
                elif in_answer_section and line_stripped:
                    if not (line_stripped.startswith('[') and '](' in line_stripped and line_stripped.endswith(')')):
                        current_answer.append(line_stripped)
            
            # Handle last answer
            if in_answer_section and current_answer:
                answers.append('\n'.join(current_answer).strip())
            
            return answers
            
        except Exception as e:
            logger.error(f"❌ Error extracting all answers: {e}")
            return []
    
    def _clean_answer_text(self, answer_text: str) -> str:
        """Clean and format the extracted answer text"""
        lines = answer_text.split('\n')
        clean_lines = []
        
        for line in lines:
            line = line.strip()
            
            if not line:
                continue
            
            # Skip noise patterns
            if any(noise in line.lower() for noise in [
                'words |', 'characters', 'drop your files', 'browser redirect',
                'upsc', 'install', 'home', 'discover', 'account'
            ]):
                continue
            
            # Skip standalone citation numbers
            if re.match(r'^\[\d+\]$', line):
                continue
            
            # Skip repeated questions
            if line.startswith('/') and line.endswith('?'):
                continue
            
            if len(line) >= 3:
                clean_lines.append(line)
        
        # Join with newlines to preserve structure
        cleaned = '\n'.join(clean_lines).strip()
        
        # Remove inline citation numbers
        cleaned = re.sub(r'\[\d+\]', '', cleaned)
        
        # Normalize whitespace
        cleaned = re.sub(r'\n\s*\n\s*\n+', '\n\n', cleaned)
        cleaned = re.sub(r'[ \t]+', ' ', cleaned)
        
        return cleaned
    
    async def _save_as_reference(self, content: str) -> None:
        """Save content as the new reference file"""
        try:
            self.temp_dir.mkdir(parents=True, exist_ok=True)
            
            with open(self.reference_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"💾 Saved new reference file ({len(content)} chars)")
            
        except Exception as e:
            logger.error(f"❌ Error saving reference file: {e}")
    
    async def _cleanup_downloaded_file(self, downloaded_file: Path) -> None:
        """Remove the processed downloaded file"""
        try:
            if downloaded_file.exists():
                downloaded_file.unlink()
                logger.info(f"🗑️ Cleaned up downloaded file: {downloaded_file.name}")
        except Exception as e:
            logger.error(f"❌ Error cleaning up file: {e}")
    
    async def cleanup_temp_directory(self) -> None:
        """Clean up all files in temp directory except essential ones"""
        try:
            essential_files = {'README.md', 'current_response.md', 'last_response.md', 'sliding_window_state.json'}
            
            if self.temp_dir.exists():
                for file_path in self.temp_dir.iterdir():
                    if file_path.is_file() and file_path.name not in essential_files:
                        file_path.unlink()
                        logger.info(f"🗑️ Cleaned up: {file_path.name}")
            
            logger.info("✅ Temp directory cleanup completed")
            
        except Exception as e:
            logger.error(f"❌ Error cleaning temp directory: {e}")
    
    async def get_stats(self) -> Dict[str, any]:
        """Get content differ statistics"""
        try:
            stats = {
                "reference_exists": self.reference_file.exists(),
                "reference_size": self.reference_file.stat().st_size if self.reference_file.exists() else 0,
                "temp_files_count": len(list(self.temp_dir.glob("*.md"))) if self.temp_dir.exists() else 0,
                "last_updated": datetime.now().isoformat()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error getting stats: {e}")
            return {}