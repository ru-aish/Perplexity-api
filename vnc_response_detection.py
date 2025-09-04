#!/usr/bin/env python3
"""
VNC Response Detection Integration
Integrates the improved color detector with VNC manager for automatic response detection
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable

# Add server directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from vnc_color_detector_v2 import ImprovedVNCColorDetector

class VNCResponseDetectionManager:
    """Manages VNC response detection and triggers download when complete"""
    
    def __init__(self, display=":99", download_callback: Optional[Callable] = None):
        self.display = display
        self.detector = ImprovedVNCColorDetector(display=display)
        self.download_callback = download_callback
        self.detection_active = False
        self.detection_task = None
        
        # Configure detector for integration
        self.detector.min_stable_count = 2  # Faster detection for real-time use
        
        print(f"🔗 VNC Response Detection Manager initialized")
        print(f"📍 Monitoring: x:{self.detector.target_x_start}-{self.detector.target_x_end}, y:{self.detector.target_y_start}-{self.detector.target_y_end}")
    
    async def start_detection(self) -> bool:
        """Start async detection monitoring"""
        if self.detection_active:
            print("⚠️ Detection already active")
            return False
        
        try:
            self.detection_active = True
            self.detection_task = asyncio.create_task(self._detection_loop())
            print("🚀 VNC response detection started")
            return True
        except Exception as e:
            print(f"❌ Failed to start detection: {e}")
            self.detection_active = False
            return False
    
    async def stop_detection(self):
        """Stop detection monitoring"""
        if not self.detection_active:
            return
        
        self.detection_active = False
        if self.detection_task:
            self.detection_task.cancel()
            try:
                await self.detection_task
            except asyncio.CancelledError:
                pass
        
        print("🛑 VNC response detection stopped")
    
    async def _detection_loop(self):
        """Main detection loop running asynchronously"""
        print("🔍 Starting detection loop...")
        consecutive_errors = 0
        max_errors = 5
        
        try:
            while self.detection_active:
                try:
                    # Check for state change
                    if self.detector._detect_state_change():
                        detection_count = self.detector.detection_count + 1
                        self.detector.detection_count = detection_count
                        
                        print(f"✅ DETECTION #{detection_count}: Perplexity response completed!")
                        print(f"🎉 UI state changed - triggering download...")
                        
                        # Trigger download callback if provided
                        if self.download_callback:
                            try:
                                if asyncio.iscoroutinefunction(self.download_callback):
                                    await self.download_callback()
                                else:
                                    self.download_callback()
                                print("📥 Download callback executed successfully")
                            except Exception as e:
                                print(f"❌ Download callback failed: {e}")
                        else:
                            print("📥 No download callback configured")
                        
                        # Reset error counter on successful detection
                        consecutive_errors = 0
                    
                    # Reset error counter on successful state check
                    consecutive_errors = 0
                    
                except Exception as e:
                    consecutive_errors += 1
                    print(f"⚠️ Detection error ({consecutive_errors}/{max_errors}): {e}")
                    
                    if consecutive_errors >= max_errors:
                        print(f"❌ Too many errors, stopping detection")
                        break
                
                # Wait before next check (non-blocking)
                await asyncio.sleep(0.5)
                
        except asyncio.CancelledError:
            print("🔄 Detection loop cancelled")
        except Exception as e:
            print(f"❌ Critical error in detection loop: {e}")
        finally:
            self.detection_active = False
    
    def test_detection_sync(self):
        """Synchronous test for debugging"""
        print("🧪 Testing detection capabilities...")
        self.detector.test_single_capture()
    
    async def wait_for_single_detection(self, timeout: int = 120) -> bool:
        """Wait for a single detection event with timeout"""
        print(f"⏳ Waiting for single detection (timeout: {timeout}s)...")
        
        start_time = asyncio.get_event_loop().time()
        initial_count = self.detector.detection_count
        
        # Start detection
        await self.start_detection()
        
        try:
            while self.detection_active:
                current_time = asyncio.get_event_loop().time()
                
                # Check timeout
                if current_time - start_time > timeout:
                    print(f"⏰ Detection timeout after {timeout} seconds")
                    return False
                
                # Check if we got a new detection
                if self.detector.detection_count > initial_count:
                    print(f"✅ Detection completed in {current_time - start_time:.1f} seconds")
                    return True
                
                await asyncio.sleep(0.1)
            
            return False
            
        finally:
            await self.stop_detection()

# Example usage and testing functions
async def example_download_callback():
    """Example download callback function"""
    print("📥 DOWNLOAD TRIGGERED!")
    print("   This is where you would:")
    print("   1. Copy content from Perplexity")
    print("   2. Save to MD file")
    print("   3. Process the response")
    
    # Simulate download work
    await asyncio.sleep(1)
    print("   ✅ Download completed!")

async def test_integration():
    """Test the integration"""
    print("🧪 Testing VNC Response Detection Integration")
    print("=" * 50)
    
    # Create manager with callback
    manager = VNCResponseDetectionManager(
        display=":99",
        download_callback=example_download_callback
    )
    
    # Test basic functionality
    print("\n1. Testing basic detection capabilities:")
    manager.test_detection_sync()
    
    print("\n2. Testing async detection for 30 seconds:")
    print("   (Send a query to Perplexity to trigger detection)")
    
    # Wait for a single detection with timeout
    detected = await manager.wait_for_single_detection(timeout=30)
    
    if detected:
        print("✅ Integration test successful!")
    else:
        print("⏰ No detection within timeout - try sending a Perplexity query")
    
    print("\n🏁 Integration test completed")

def main():
    """Main function for testing"""
    import argparse
    
    parser = argparse.ArgumentParser(description="VNC Response Detection Integration")
    parser.add_argument("--test", action="store_true", help="Run integration test")
    parser.add_argument("--display", default=":99", help="VNC display")
    parser.add_argument("--timeout", type=int, default=30, help="Test timeout in seconds")
    
    args = parser.parse_args()
    
    if args.test:
        # Run async test
        asyncio.run(test_integration())
    else:
        # Run basic sync test
        manager = VNCResponseDetectionManager(display=args.display)
        manager.test_detection_sync()

if __name__ == "__main__":
    main()