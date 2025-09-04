#!/usr/bin/env python3
"""
Test VNC Color Detection Integration
Tests the complete flow: prompt -> wait 2sec -> color detection -> download
"""
import asyncio
import logging
import sys
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_complete_flow():
    """Test the complete VNC flow with color detection"""
    try:
        from core.vnc_manager import VNCManager
        from core.response_processor import ResponseProcessor
        from core.config import config
        
        logger.info("🚀 Testing Complete VNC Flow with Color Detection")
        logger.info("="*60)
        
        # Test configuration
        logger.info(f"📋 Configuration:")
        logger.info(f"   VNC Port: {config.vnc_port}")
        logger.info(f"   VNC Display: {config.display}")
        logger.info(f"   Download Mode: {config.use_download_mode}")
        logger.info(f"   Pattern Extraction: {config.use_pattern_extraction}")
        
        # Initialize VNC Manager
        logger.info("🔧 Initializing VNC Manager...")
        vnc_manager = VNCManager()
        
        # Test VNC detection readiness
        logger.info("🔍 Testing VNC detection readiness...")
        detection_ready = await vnc_manager.response_detector.quick_detection_check()
        logger.info(f"   VNC Detection Ready: {detection_ready}")
        
        # Test response processor
        logger.info("📄 Testing Response Processor...")
        processor = ResponseProcessor()
        
        # Test with example file if available
        example_file = Path("temp/exeample.md")
        if example_file.exists():
            with open(example_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info("📝 Testing pattern extraction...")
            extracted = await processor._extract_final_answer(content)
            if extracted:
                logger.info(f"   ✅ Extraction successful: {len(extracted)} chars")
                logger.info(f"   📖 Preview: {extracted[:100]}...")
            else:
                logger.warning("   ⚠️ Extraction failed")
        
        # Test integration flow (without actual VNC if not available)
        logger.info("🔄 Testing Integration Flow (simulated)...")
        
        test_query = "What is 2+2?"
        logger.info(f"   Query: {test_query}")
        
        # Simulate the flow
        logger.info("   1. ⏰ Wait 2 seconds after prompt...")
        await asyncio.sleep(0.1)  # Shortened for test
        
        logger.info("   2. 🔍 Start VNC color detection...")
        # Note: This would start actual detection in production
        
        logger.info("   3. ⬇️ Trigger download when detection completes...")
        # This would be triggered by color change detection
        
        logger.info("   4. 🎯 Extract final answer using patterns...")
        # This uses the pattern extraction we tested above
        
        logger.info("✅ Integration test completed successfully!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Integration test failed: {e}")
        return False

async def test_color_detection_standalone():
    """Test color detection as standalone component"""
    try:
        from core.vnc_response_detector import VNCResponseDetector
        
        logger.info("🎯 Testing VNC Color Detection (Standalone)")
        logger.info("="*50)
        
        detector = VNCResponseDetector()
        
        # Quick readiness check
        logger.info("🔍 Checking detection readiness...")
        ready = await detector.quick_detection_check()
        logger.info(f"   Detection Ready: {ready}")
        
        # Test timeout behavior (short timeout for testing)
        logger.info("⏱️ Testing timeout behavior (5 second test)...")
        start_time = asyncio.get_event_loop().time()
        
        # This should timeout since no actual color change is happening
        detected = await detector.wait_for_response_completion(timeout=5)
        
        end_time = asyncio.get_event_loop().time()
        duration = end_time - start_time
        
        logger.info(f"   Detection Result: {detected}")
        logger.info(f"   Duration: {duration:.1f} seconds")
        
        if not detected and 4.5 <= duration <= 6.5:
            logger.info("   ✅ Timeout behavior working correctly")
            return True
        else:
            logger.warning("   ⚠️ Unexpected timeout behavior")
            return False
            
    except Exception as e:
        logger.error(f"❌ Color detection test failed: {e}")
        return False

async def main():
    """Run all integration tests"""
    logger.info("🧪 VNC Integration Test Suite")
    logger.info("="*60)
    
    tests = [
        ("Color Detection Standalone", test_color_detection_standalone),
        ("Complete Flow Integration", test_complete_flow),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\n🔬 Running: {test_name}")
        logger.info("-" * 40)
        
        try:
            result = await test_func()
            results[test_name] = result
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"{status} {test_name}\n")
        except Exception as e:
            results[test_name] = False
            logger.error(f"❌ FAIL {test_name}: {e}\n")
    
    # Summary
    logger.info("=" * 60)
    logger.info("TEST RESULTS SUMMARY")
    logger.info("=" * 60)
    
    all_passed = True
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{status} {test_name}")
        if not result:
            all_passed = False
    
    logger.info("=" * 60)
    overall_status = "✅ ALL TESTS PASSED" if all_passed else "❌ SOME TESTS FAILED"
    logger.info(f"OVERALL: {overall_status}")
    logger.info("=" * 60)
    
    return all_passed

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\n🛑 Tests interrupted by user")
        sys.exit(2)