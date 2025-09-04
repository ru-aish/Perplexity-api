#!/usr/bin/env python3
"""
System Test Script for VNC-Perplexity API
Tests the complete pipeline with pattern extraction
"""
import asyncio
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_pattern_extraction():
    """Test pattern extraction on example file"""
    try:
        from extract_final_answers import extract_final_answer
        
        example_file = Path("temp/exeample.md")
        if not example_file.exists():
            logger.error("❌ Example file not found")
            return False
        
        result = extract_final_answer(str(example_file))
        if result:
            logger.info(f"✅ Pattern extraction successful: {len(result)} chars")
            logger.info(f"📝 Preview: {result[:100]}...")
            return True
        else:
            logger.error("❌ Pattern extraction failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Pattern extraction test failed: {e}")
        return False

async def test_response_processor():
    """Test response processor with extraction"""
    try:
        from core.response_processor import ResponseProcessor
        
        processor = ResponseProcessor()
        
        # Test with example file content
        example_file = Path("temp/exeample.md")
        if example_file.exists():
            with open(example_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Test extraction method
            extracted = await processor._extract_final_answer(content)
            if extracted:
                logger.info(f"✅ Response processor extraction successful: {len(extracted)} chars")
                return True
            else:
                logger.warning("⚠️ Response processor extraction returned None")
                return False
        else:
            logger.warning("⚠️ Example file not found for processor test")
            return False
            
    except Exception as e:
        logger.error(f"❌ Response processor test failed: {e}")
        return False

async def test_config():
    """Test configuration"""
    try:
        from core.config import config
        
        logger.info(f"🔧 VNC Port: {config.vnc_port}")
        logger.info(f"🔧 Download Mode: {config.use_download_mode}")
        logger.info(f"🔧 Pattern Extraction: {config.use_pattern_extraction}")
        logger.info(f"🔧 Display: {config.display}")
        logger.info(f"🔧 Temp Dir: {config.temp_dir}")
        
        # Check if directories exist
        if config.temp_dir.exists():
            logger.info("✅ Temp directory exists")
        else:
            logger.warning("⚠️ Temp directory does not exist")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Config test failed: {e}")
        return False

async def main():
    """Run all tests"""
    logger.info("🚀 Starting VNC-Perplexity System Tests")
    
    tests = [
        ("Configuration", test_config),
        ("Pattern Extraction", test_pattern_extraction),
        ("Response Processor", test_response_processor),
    ]
    
    results = {}
    for test_name, test_func in tests:
        logger.info(f"🧪 Running {test_name} test...")
        try:
            result = await test_func()
            results[test_name] = result
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"{status} {test_name}")
        except Exception as e:
            results[test_name] = False
            logger.error(f"❌ FAIL {test_name}: {e}")
    
    logger.info("\n" + "="*50)
    logger.info("TEST RESULTS SUMMARY:")
    logger.info("="*50)
    
    all_passed = True
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{status} {test_name}")
        if not result:
            all_passed = False
    
    logger.info("="*50)
    overall_status = "✅ ALL TESTS PASSED" if all_passed else "❌ SOME TESTS FAILED"
    logger.info(f"OVERALL: {overall_status}")
    logger.info("="*50)

if __name__ == "__main__":
    asyncio.run(main())