#!/usr/bin/env python3
"""
Test script for the new markdown extraction functionality
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the server directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.vnc_manager import VNCManager


async def test_markdown_extraction():
    """Test the markdown extraction with the example file"""
    print("🧪 Testing Markdown Extraction")
    print("=" * 50)
    
    # Initialize VNC manager
    vnc_manager = VNCManager()
    
    # Path to the example markdown file
    example_file = Path("/home/rudra/Code/autoEmail/server/temp/exeample.md")
    
    if not example_file.exists():
        print(f"❌ Example file not found: {example_file}")
        return
    
    # Read the example file
    with open(example_file, 'r', encoding='utf-8') as f:
        md_content = f.read()
    
    print(f"📄 Read {len(md_content)} characters from example file")
    
    # Test the extraction
    extracted_answer = await vnc_manager._extract_final_answer_from_markdown(md_content)
    
    if extracted_answer:
        print(f"✅ Successfully extracted answer:")
        print(f"📏 Length: {len(extracted_answer)} characters")
        print(f"📝 Content preview:")
        print("-" * 30)
        print(extracted_answer[:500] + "..." if len(extracted_answer) > 500 else extracted_answer)
        print("-" * 30)
        
        # Save extracted answer to test file
        test_output = Path("/home/rudra/Code/autoEmail/server/temp/test_extracted_answer.md")
        with open(test_output, 'w', encoding='utf-8') as f:
            f.write(extracted_answer)
        print(f"💾 Saved extracted answer to: {test_output}")
        
    else:
        print("❌ Failed to extract answer")
    
    print("\n🎯 Test completed!")


if __name__ == "__main__":
    asyncio.run(test_markdown_extraction())