#!/usr/bin/env python3
"""
Integrated VNC Color Detection for Response Completion
Async wrapper for the VNC color detection system
"""
import asyncio
import subprocess
import logging
import os
import time
from datetime import datetime
from typing import Optional, Callable
from pathlib import Path

logger = logging.getLogger(__name__)


class VNCResponseDetector:
    """Async VNC color detection for response completion"""
    
    def __init__(self, display=":99"):
        self.display = display
        self.is_monitoring = False
        self.detection_process = None
        
        # Target coordinates for the button state change
        self.target_x_start = 1339
        self.target_x_end = 1375
        self.target_y_start = 999
        self.target_y_end = 1037
        
        # Center point for monitoring
        self.center_x = (self.target_x_start + self.target_x_end) // 2  # 1357
        self.center_y = (self.target_y_start + self.target_y_end) // 2  # 1018
    
    async def wait_for_response_completion(self, timeout: int = 120) -> bool:
        """
        Wait for response completion detection
        Returns True if completion detected, False if timeout
        """
        logger.info(f"🔍 Starting VNC color detection (timeout: {timeout}s)")
        
        try:
            # Start monitoring process
            start_time = time.time()
            
            # Use the enhanced color detector script
            script_path = Path(__file__).parent.parent / "vnc_color_detector_v2.py"
            if not script_path.exists():
                logger.error(f"❌ Color detector script not found: {script_path}")
                return False
            
            # Start the detection process with timeout handling
            self.detection_process = await asyncio.create_subprocess_exec(
                "python", str(script_path), "--once", "--timeout", str(timeout),
                env={**os.environ, "DISPLAY": self.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            self.is_monitoring = True
            
            # Wait for process completion or timeout
            try:
                await asyncio.wait_for(self.detection_process.wait(), timeout=timeout + 5)
                
                # Check return code
                if self.detection_process.returncode == 0:
                    logger.info("✅ DETECTION: Response completion detected!")
                    return True
                elif self.detection_process.returncode == 1:
                    logger.warning("⏰ TIMEOUT: No response completion detected")
                    return False
                else:
                    logger.error(f"❌ Detection process failed with code: {self.detection_process.returncode}")
                    return False
                    
            except asyncio.TimeoutError:
                logger.warning("⏰ Detection process timed out")
                await self.stop_monitoring()
                return False
                
        except Exception as e:
            logger.error(f"❌ Error in response detection: {e}")
            await self.stop_monitoring()
            return False
        finally:
            self.is_monitoring = False
    
    async def start_monitoring_async(self, callback: Optional[Callable] = None) -> bool:
        """Start async monitoring with optional callback"""
        logger.info("🔍 Starting async VNC monitoring...")
        
        try:
            script_path = Path(__file__).parent.parent / "vnc_color_detector_v2.py"
            if not script_path.exists():
                logger.error(f"❌ Color detector script not found: {script_path}")
                return False
            
            # Start monitoring process
            self.detection_process = await asyncio.create_subprocess_exec(
                "python", str(script_path), "--async",
                env={**os.environ, "DISPLAY": self.display},
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            self.is_monitoring = True
            
            # Monitor stdout for detection events
            if callback:
                asyncio.create_task(self._monitor_output(callback))
            
            logger.info("✅ Async VNC monitoring started")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error starting async monitoring: {e}")
            return False
    
    async def _monitor_output(self, callback: Callable):
        """Monitor process output and trigger callback on detection"""
        try:
            if not self.detection_process or not self.detection_process.stdout:
                return
                
            async for line in self.detection_process.stdout:
                line_str = line.decode().strip()
                
                if "DETECTION: Response completion detected" in line_str:
                    logger.info("🎯 VNC detection callback triggered")
                    if callback:
                        await callback()
                elif "ERROR" in line_str:
                    logger.error(f"❌ VNC detection error: {line_str}")
                    
        except Exception as e:
            logger.error(f"❌ Error monitoring VNC detection output: {e}")
    
    async def stop_monitoring(self):
        """Stop the monitoring process"""
        if self.detection_process and self.is_monitoring:
            try:
                self.detection_process.terminate()
                await asyncio.wait_for(self.detection_process.wait(), timeout=5.0)
                logger.info("🛑 VNC monitoring stopped")
            except asyncio.TimeoutError:
                self.detection_process.kill()
                logger.warning("⚠️ VNC monitoring process killed (timeout)")
            except Exception as e:
                logger.error(f"❌ Error stopping VNC monitoring: {e}")
            finally:
                self.is_monitoring = False
    
    async def quick_detection_check(self) -> bool:
        """Quick one-time detection check"""
        logger.info("🔍 Performing quick VNC detection check...")
        
        try:
            # Use xdotool or similar to take a quick screenshot and check
            result = await asyncio.create_subprocess_exec(
                "python", "-c", 
                f"""
import subprocess
import sys
import os
os.environ['DISPLAY'] = '{self.display}'

# Quick screenshot check using scrot
try:
    result = subprocess.run(['scrot', '-a', '{self.target_x_start},{self.target_y_start},{self.target_x_end - self.target_x_start},{self.target_y_end - self.target_y_start}', '-'], 
                          capture_output=True, timeout=5)
    if result.returncode == 0:
        print("DETECTION_READY")
        sys.exit(0)
    else:
        sys.exit(1)
except Exception as e:
    print(f"ERROR: {{e}}")
    sys.exit(2)
""",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await result.wait()
            
            if result.returncode == 0:
                logger.info("✅ VNC detection system ready")
                return True
            else:
                logger.warning("⚠️ VNC detection system not ready")
                return False
                
        except Exception as e:
            logger.error(f"❌ Quick detection check failed: {e}")
            return False


# Async context manager for easy use
class VNCDetectionContext:
    """Context manager for VNC detection"""
    
    def __init__(self, display=":99", timeout=120):
        self.detector = VNCResponseDetector(display)
        self.timeout = timeout
        
    async def __aenter__(self):
        return self.detector
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.detector.stop_monitoring()


# Example usage function
async def wait_for_completion_example():
    """Example of how to use the VNC detection"""
    async with VNCDetectionContext() as detector:
        # Wait for response completion
        completed = await detector.wait_for_response_completion(timeout=60)
        
        if completed:
            print("✅ Response completed - ready to download!")
            return True
        else:
            print("⏰ Timeout - proceeding without detection")
            return False


if __name__ == "__main__":
    asyncio.run(wait_for_completion_example())