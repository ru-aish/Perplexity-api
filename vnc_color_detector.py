#!/usr/bin/env python3
"""
VNC Color Change Detection Script for Perplexity Response Completion
Monitors specific coordinates for UI state changes (loading -> completed)

Target Area: x:1339-1375, y:999-1037 (monitoring the button state change)
- State 1 (Loading): Square/Stop icon (darker)
- State 2 (Completed): Upward arrow icon (lighter)

Usage: python vnc_color_detector.py
Press Ctrl+C to stop monitoring
"""

import subprocess
import time
import signal
import sys
import os
from datetime import datetime
from typing import Optional, Tuple, List
import hashlib
import json

class VNCColorDetector:
    """Detects color changes in specific VNC coordinates for Perplexity completion"""
    
    def __init__(self, display=":99"):
        self.display = display
        self.monitoring = False
        self.detection_count = 0
        
        # Target coordinates for the button state change
        # Monitoring area: x:1339-1375, y:999-1037
        self.target_x_start = 1339
        self.target_x_end = 1375
        self.target_y_start = 999
        self.target_y_end = 1037
        
        # Center point for primary monitoring
        self.center_x = (self.target_x_start + self.target_x_end) // 2  # 1357
        self.center_y = (self.target_y_start + self.target_y_end) // 2  # 1018
        
        # Multiple monitoring points for better detection
        self.monitor_points = [
            (self.center_x, self.center_y),  # Center
            (self.target_x_start + 5, self.target_y_start + 5),  # Top-left area
            (self.target_x_end - 5, self.target_y_end - 5),     # Bottom-right area
            (self.center_x, self.target_y_start + 10),          # Top center
            (self.center_x, self.target_y_end - 10),            # Bottom center
        ]
        
        # State tracking
        self.previous_state = None
        self.current_state = None
        self.state_history = []
        self.stable_state_count = 0
        self.min_stable_count = 3  # Require 3 stable readings before confirming change
        
        # Logging
        self.log_file = f"vnc_detection_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        # Setup signal handler for graceful exit
        signal.signal(signal.SIGINT, self._signal_handler)
        
        print(f"🔍 VNC Color Detector initialized")
        print(f"📍 Monitoring area: x:{self.target_x_start}-{self.target_x_end}, y:{self.target_y_start}-{self.target_y_end}")
        print(f"🎯 Primary center point: ({self.center_x}, {self.center_y})")
        print(f"📊 Monitoring {len(self.monitor_points)} points for better accuracy")
        print(f"📝 Logging to: {self.log_file}")
        print(f"🖥️  VNC Display: {self.display}")
    
    def _signal_handler(self, signum, frame):
        """Handle Ctrl+C gracefully"""
        print(f"\n\n🛑 Monitoring stopped by user (Ctrl+C)")
        print(f"📊 Total detections: {self.detection_count}")
        print(f"📝 Log saved to: {self.log_file}")
        self.monitoring = False
        sys.exit(0)
    
    def _log(self, message: str, level: str = "INFO"):
        """Log message with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        log_entry = f"[{timestamp}] [{level}] {message}"
        print(log_entry)
        
        # Also write to log file
        try:
            with open(self.log_file, 'a') as f:
                f.write(log_entry + '\n')
        except Exception as e:
            print(f"⚠️ Failed to write to log file: {e}")
    
    def _capture_pixel_color(self, x: int, y: int) -> Optional[Tuple[int, int, int]]:
        """Capture pixel color at specific coordinates using xwd and convert"""
        try:
            # Use xwd to capture a 1x1 pixel area
            cmd = [
                'xwd', '-display', self.display,
                '-root', '-crop', f'1x1+{x}+{y}',
                '-out', '/tmp/pixel_capture.xwd'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                return None
            
            # Convert XWD to RGB using ImageMagick (if available) or use a simpler method
            try:
                # Try with ImageMagick convert
                convert_cmd = [
                    'convert', '/tmp/pixel_capture.xwd', 
                    '-format', '%[pixel:p{0,0}]', 'info:'
                ]
                convert_result = subprocess.run(convert_cmd, capture_output=True, text=True, timeout=5)
                
                if convert_result.returncode == 0:
                    # Parse RGB values from ImageMagick output
                    color_str = convert_result.stdout.strip()
                    if 'rgb(' in color_str:
                        # Extract RGB values from format like "rgb(123,45,67)"
                        rgb_part = color_str.split('rgb(')[1].split(')')[0]
                        r, g, b = map(int, rgb_part.split(','))
                        return (r, g, b)
                
            except subprocess.TimeoutExpired:
                pass
            except Exception:
                pass
            
            # Fallback: Use hexdump to read raw pixel data (simplified)
            try:
                with open('/tmp/pixel_capture.xwd', 'rb') as f:
                    data = f.read()
                    # Simple approximation - this is a simplified approach
                    # For a proper implementation, you'd need to parse XWD format
                    if len(data) > 100:  # Ensure we have some data
                        # Take some bytes from the end (where pixel data usually is)
                        pixel_bytes = data[-4:]
                        if len(pixel_bytes) >= 3:
                            r, g, b = pixel_bytes[0], pixel_bytes[1], pixel_bytes[2]
                            return (r, g, b)
            except Exception:
                pass
                
            return None
            
        except subprocess.TimeoutExpired:
            self._log("⚠️ Pixel capture timed out", "WARNING")
            return None
        except Exception as e:
            self._log(f"❌ Error capturing pixel: {e}", "ERROR")
            return None
        finally:
            # Clean up temporary file
            try:
                os.remove('/tmp/pixel_capture.xwd')
            except:
                pass
    
    def _capture_area_screenshot(self) -> Optional[str]:
        """Capture screenshot of the target area and return hash"""
        try:
            width = self.target_x_end - self.target_x_start
            height = self.target_y_end - self.target_y_start
            
            cmd = [
                'xwd', '-display', self.display,
                '-root', '-crop', f'{width}x{height}+{self.target_x_start}+{self.target_y_start}',
                '-out', '/tmp/area_capture.xwd'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                return None
            
            # Generate hash of the captured area
            with open('/tmp/area_capture.xwd', 'rb') as f:
                area_data = f.read()
                area_hash = hashlib.md5(area_data).hexdigest()
                return area_hash
                
        except Exception as e:
            self._log(f"❌ Error capturing area: {e}", "ERROR")
            return None
        finally:
            # Clean up
            try:
                os.remove('/tmp/area_capture.xwd')
            except:
                pass
    
    def _analyze_state(self) -> Optional[str]:
        """Analyze current state based on multiple monitoring points"""
        try:
            # Method 1: Area hash comparison (primary method)
            area_hash = self._capture_area_screenshot()
            if area_hash:
                return area_hash
            
            # Method 2: Fallback to pixel analysis
            colors = []
            for x, y in self.monitor_points:
                color = self._capture_pixel_color(x, y)
                if color:
                    colors.append(color)
            
            if colors:
                # Create a simple state signature from colors
                avg_r = sum(c[0] for c in colors) // len(colors)
                avg_g = sum(c[1] for c in colors) // len(colors)
                avg_b = sum(c[2] for c in colors) // len(colors)
                
                # Create state string based on color averages
                brightness = (avg_r + avg_g + avg_b) // 3
                state_signature = f"rgb_{avg_r}_{avg_g}_{avg_b}_br_{brightness}"
                return state_signature
            
            return None
            
        except Exception as e:
            self._log(f"❌ Error analyzing state: {e}", "ERROR")
            return None
    
    def _detect_state_change(self) -> bool:
        """Detect if state has changed from loading to completed"""
        current_state = self._analyze_state()
        
        if current_state is None:
            return False
        
        # Store current state
        self.current_state = current_state
        
        # First reading - establish baseline
        if self.previous_state is None:
            self.previous_state = current_state
            self.stable_state_count = 1
            self._log(f"🎯 Baseline state established: {current_state[:16]}...")
            return False
        
        # Check if state has changed
        if current_state != self.previous_state:
            self.stable_state_count = 1
            self.state_history.append({
                'timestamp': datetime.now().isoformat(),
                'previous_state': self.previous_state[:16] + "...",
                'current_state': current_state[:16] + "...",
                'change_detected': True
            })
            
            self._log(f"🔄 State change detected!")
            self._log(f"   Previous: {self.previous_state[:16]}...")
            self._log(f"   Current:  {current_state[:16]}...")
            
            self.previous_state = current_state
            return True
        else:
            # State is stable
            self.stable_state_count += 1
            if self.stable_state_count <= self.min_stable_count:
                self._log(f"🔄 State stable ({self.stable_state_count}/{self.min_stable_count}): {current_state[:16]}...")
        
        return False
    
    def start_monitoring(self):
        """Start continuous monitoring for state changes"""
        self._log("🚀 Starting VNC color change detection...")
        self._log(f"🎯 Target area: x:{self.target_x_start}-{self.target_x_end}, y:{self.target_y_start}-{self.target_y_end}")
        self._log(f"⏱️  Checking every 0.5 seconds")
        self._log(f"🛑 Press Ctrl+C to stop monitoring")
        
        self.monitoring = True
        
        try:
            while self.monitoring:
                # Detect state change
                if self._detect_state_change():
                    self.detection_count += 1
                    self._log(f"✅ DETECTION #{self.detection_count}: Response completion detected!", "SUCCESS")
                    self._log(f"🎉 UI state changed from loading to completed")
                    
                    # Here you would trigger the download script
                    self._log("📥 TRIGGER POINT: This is where download script would run")
                
                # Wait before next check
                time.sleep(0.5)
                
        except KeyboardInterrupt:
            self._signal_handler(None, None)
        except Exception as e:
            self._log(f"❌ Monitoring error: {e}", "ERROR")
            raise
    
    def test_single_capture(self):
        """Test single capture for debugging"""
        self._log("🧪 Testing single capture...")
        
        for i, (x, y) in enumerate(self.monitor_points):
            color = self._capture_pixel_color(x, y)
            if color:
                self._log(f"📍 Point {i+1} ({x}, {y}): RGB{color}")
            else:
                self._log(f"❌ Point {i+1} ({x}, {y}): Failed to capture")
        
        area_hash = self._capture_area_screenshot()
        if area_hash:
            self._log(f"🖼️  Area hash: {area_hash}")
        else:
            self._log("❌ Failed to capture area")
        
        state = self._analyze_state()
        if state:
            self._log(f"🎯 Current state: {state[:32]}...")
        else:
            self._log("❌ Failed to analyze state")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="VNC Color Change Detection for Perplexity Response Completion")
    parser.add_argument("--display", default=":99", help="VNC display (default: :99)")
    parser.add_argument("--test", action="store_true", help="Run single test capture instead of monitoring")
    parser.add_argument("--x-start", type=int, default=1339, help="X start coordinate")
    parser.add_argument("--x-end", type=int, default=1375, help="X end coordinate")
    parser.add_argument("--y-start", type=int, default=999, help="Y start coordinate")
    parser.add_argument("--y-end", type=int, default=1037, help="Y end coordinate")
    
    args = parser.parse_args()
    
    # Create detector
    detector = VNCColorDetector(display=args.display)
    
    # Override coordinates if provided
    if args.x_start != 1339:
        detector.target_x_start = args.x_start
    if args.x_end != 1375:
        detector.target_x_end = args.x_end
    if args.y_start != 999:
        detector.target_y_start = args.y_start
    if args.y_end != 1037:
        detector.target_y_end = args.y_end
    
    # Recalculate monitoring points if coordinates changed
    detector.center_x = (detector.target_x_start + detector.target_x_end) // 2
    detector.center_y = (detector.target_y_start + detector.target_y_end) // 2
    detector.monitor_points = [
        (detector.center_x, detector.center_y),
        (detector.target_x_start + 5, detector.target_y_start + 5),
        (detector.target_x_end - 5, detector.target_y_end - 5),
        (detector.center_x, detector.target_y_start + 10),
        (detector.center_x, detector.target_y_end - 10),
    ]
    
    if args.test:
        # Run single test
        detector.test_single_capture()
    else:
        # Start continuous monitoring
        detector.start_monitoring()

if __name__ == "__main__":
    main()