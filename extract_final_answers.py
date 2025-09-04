#!/usr/bin/env python3
"""
Final Answer Extractor for VNC-Perplexity Downloads
Extracts clean final answers from the downloaded MD files
"""
import re
import sys
import logging
from pathlib import Path
from typing import List, Dict, Optional

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class PerplexityResponseExtractor:
    """Extracts final answers from Perplexity response files"""
    
    def __init__(self):
        self.answer_patterns = [
            # Pattern for "# Answer (GPT-5):" sections
            r'# Answer \(GPT-5\):\s*\n(.*?)(?=\n# |---|\n\n# |\Z)',
            # Pattern for standalone answers after queries
            r'# /.*?\n\s*# Answer \(GPT-5\):\s*\n(.*?)(?=\n# |---|\n\n# |\Z)',
            # Pattern for direct responses
            r'# Answer:\s*\n(.*?)(?=\n# |---|\n\n# |\Z)',
        ]
        
        self.cleanup_patterns = [
            # Remove citations in square brackets
            r'\[\d+\]',
            # Remove excessive whitespace
            r'\n{3,}',
            # Remove markdown links that are just citations
            r'\[(\d+)\]\(.*?\)',
        ]
        
        self.noise_patterns = [
            # Remove searcher headers
            r'^# searcher\d+.*?\n',
            # Remove citation blocks
            r'# Citations:.*?(?=\n# |\Z)',
            # Remove repeated query blocks
            r'# /.*?\n(?=# Answer|\n# /)',
            # Remove separator lines
            r'^---\s*$',
        ]
    
    def extract_responses(self, content: str) -> List[Dict[str, str]]:
        """Extract all responses from the content"""
        responses = []
        
        # First, clean up the content
        cleaned_content = self._clean_content(content)
        
        # Extract all query-answer pairs
        query_answer_pairs = self._extract_query_answer_pairs(cleaned_content)
        
        for query, answer in query_answer_pairs:
            if answer and len(answer.strip()) > 10:  # Only keep substantial answers
                responses.append({
                    'query': query.strip(),
                    'answer': self._clean_answer(answer)
                })
        
        return responses
    
    def _clean_content(self, content: str) -> str:
        """Clean the content by removing noise patterns"""
        cleaned = content
        
        for pattern in self.noise_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.MULTILINE | re.DOTALL)
        
        return cleaned
    
    def _extract_query_answer_pairs(self, content: str) -> List[tuple]:
        """Extract query-answer pairs from content"""
        pairs = []
        
        # Method 1: Direct pattern matching for all Answer (GPT-5) sections
        answer_pattern = r'# Answer \(GPT-5\):\s*\n(.*?)(?=\n# |---|\n\n# |\Z)'
        matches = re.findall(answer_pattern, content, re.DOTALL)
        
        for i, match in enumerate(matches):
            query = f"Query {i+1}"  # Generic query name if we can't find the specific query
            pairs.append((query, match.strip()))
        
        # Method 2: Try to find query-answer pairs
        query_answer_pattern = r'# (/.*?)\s*\n.*?# Answer \(GPT-5\):\s*\n(.*?)(?=\n# |---|\n\n# |\Z)'
        query_matches = re.findall(query_answer_pattern, content, re.DOTALL)
        
        for query, answer in query_matches:
            pairs.append((query.strip(), answer.strip()))
        
        return pairs
    
    def _clean_answer(self, answer: str) -> str:
        """Clean individual answer text"""
        cleaned = answer
        
        # Apply cleanup patterns
        for pattern in self.cleanup_patterns:
            if pattern == r'\n{3,}':
                cleaned = re.sub(pattern, '\n\n', cleaned)
            else:
                cleaned = re.sub(pattern, '', cleaned)
        
        # Remove leading/trailing whitespace
        cleaned = cleaned.strip()
        
        # Remove citation lines at the end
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
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines).strip()
    
    def get_latest_response(self, responses: List[Dict[str, str]]) -> Optional[Dict[str, str]]:
        """Get the most recent non-duplicate response"""
        if not responses:
            return None
        
        # Filter out very short responses and duplicates
        filtered_responses = []
        seen_answers = set()
        
        for response in reversed(responses):  # Start from the end (most recent)
            answer = response['answer']
            # Create a simple hash of the answer content
            answer_hash = hash(re.sub(r'\s+', ' ', answer.lower())[:100])
            
            if (len(answer) > 50 and  # Substantial answer
                answer_hash not in seen_answers and  # Not a duplicate
                not re.match(r'^\d+$', answer.strip())):  # Not just a number
                filtered_responses.append(response)
                seen_answers.add(answer_hash)
        
        return filtered_responses[0] if filtered_responses else responses[-1]


def extract_final_answer(file_path: str) -> Optional[str]:
    """Main function to extract final answer from a file"""
    try:
        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"❌ File not found: {file_path}")
            return None
        
        # Read the file
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        logger.info(f"📄 Processing file: {file_path.name} ({len(content)} chars)")
        
        # Extract responses
        extractor = PerplexityResponseExtractor()
        responses = extractor.extract_responses(content)
        
        logger.info(f"🔍 Found {len(responses)} responses")
        
        if not responses:
            logger.warning("⚠️ No responses found in file")
            return None
        
        # Get the latest/best response
        latest_response = extractor.get_latest_response(responses)
        
        if latest_response:
            logger.info(f"✅ Extracted final answer ({len(latest_response['answer'])} chars)")
            logger.info(f"📝 Query: {latest_response['query'][:100]}...")
            return latest_response['answer']
        else:
            logger.warning("⚠️ No suitable response found after filtering")
            return None
            
    except Exception as e:
        logger.error(f"❌ Error processing file: {e}")
        return None


def main():
    """CLI interface"""
    if len(sys.argv) != 2:
        print("Usage: python extract_final_answers.py <md_file_path>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    final_answer = extract_final_answer(file_path)
    
    if final_answer:
        print("\n" + "="*60)
        print("FINAL EXTRACTED ANSWER:")
        print("="*60)
        print(final_answer)
        print("="*60)
    else:
        print("❌ Could not extract final answer from file")
        sys.exit(1)


if __name__ == "__main__":
    main()