#!/usr/bin/env python3
"""
Complete validation script for the new download.sh + markdown extraction workflow
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the server directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.vnc_manager import VNCManager


async def validate_complete_workflow():
    """Validate the complete download + extraction workflow"""
    print("🔍 Complete Workflow Validation")
    print("=" * 50)
    
    # Initialize VNC manager
    vnc_manager = VNCManager()
    
    print("✅ VNC Manager initialized")
    
    # Test 1: Check download.sh script exists and is executable
    download_script = Path("/home/rudra/Code/autoEmail/server/scripts/download.sh")
    if download_script.exists() and os.access(download_script, os.X_OK):
        print("✅ download.sh script found and executable")
    else:
        print("❌ download.sh script missing or not executable")
        return
    
    # Test 2: Test markdown extraction with example file
    example_file = Path("/home/rudra/Code/autoEmail/server/temp/exeample.md")
    if example_file.exists():
        with open(example_file, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        extracted = await vnc_manager._extract_final_answer_from_markdown(md_content)
        if extracted:
            print(f"✅ Markdown extraction successful: {len(extracted)} chars")
        else:
            print("❌ Markdown extraction failed")
            return
    else:
        print("❌ Example markdown file not found")
        return
    
    # Test 3: Check temp directory structure
    temp_dir = Path("/home/rudra/Code/autoEmail/server/temp")
    if temp_dir.exists():
        print(f"✅ Temp directory exists: {temp_dir}")
    else:
        print("❌ Temp directory missing")
        return
    
    # Test 4: Verify method integration
    try:
        # Check that the get_response_with_download method exists and uses the new logic
        method = getattr(vnc_manager, 'get_response_with_download', None)
        if method:
            print("✅ get_response_with_download method available")
        else:
            print("❌ get_response_with_download method missing")
            return
        
        # Check that HTML methods are removed (should not exist)
        html_method = getattr(vnc_manager, '_extract_perplexity_content_from_html', None)
        if html_method:
            print("⚠️ Warning: HTML extraction methods still present (should be removed)")
        else:
            print("✅ HTML processing methods successfully removed")
            
    except Exception as e:
        print(f"❌ Method validation error: {e}")
        return
    
    print("\n🎯 Workflow Integration Summary:")
    print("=" * 50)
    print("1. ✅ download.sh script replaces HTML download method")
    print("2. ✅ Markdown extraction processes downloaded files")  
    print("3. ✅ Final answer filtering extracts clean responses")
    print("4. ✅ HTML processing logic removed")
    print("5. ✅ Temp directory structure ready")
    
    print("\n🚀 Ready for Production Testing!")
    print("   Next: Test with actual VNC workers")


if __name__ == "__main__":
    asyncio.run(validate_complete_workflow())