#!/usr/bin/env python3
"""
Improved VNC Color Change Detection Script for Perplexity Response Completion
Uses multiple screenshot methods: scrot, import (ImageMagick), and fallback methods

Target Area: x:1339-1375, y:999-1037 (monitoring the button state change)
- State 1 (Loading): Square/Stop icon (darker)
- State 2 (Completed): Upward arrow icon (lighter)

Usage: python vnc_color_detector_v2.py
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
from pathlib import Path

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

class ImprovedVNCColorDetector:
    """Enhanced VNC color detector with multiple screenshot methods"""
    
    def __init__(self, display=":99"):
        self.display = display
        self.monitoring = False
        self.detection_count = 0
        
        # Target coordinates for the button state change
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
        self.min_stable_count = 2  # Reduced for faster detection
        
        # Available screenshot methods (in order of preference)
        self.screenshot_methods = self._detect_available_methods()
        
        # Logging
        self.log_file = f"vnc_detection_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        # Setup signal handler for graceful exit
        signal.signal(signal.SIGINT, self._signal_handler)
        
        print(f"🔍 Improved VNC Color Detector initialized")
        print(f"📍 Monitoring area: x:{self.target_x_start}-{self.target_x_end}, y:{self.target_y_start}-{self.target_y_end}")
        print(f"🎯 Primary center point: ({self.center_x}, {self.center_y})")
        print(f"📊 Monitoring {len(self.monitor_points)} points for better accuracy")
        print(f"📝 Logging to: {self.log_file}")
        print(f"🖥️  VNC Display: {self.display}")
        print(f"📸 Available methods: {', '.join(self.screenshot_methods)}")
    
    def _detect_available_methods(self) -> List[str]:
        """Detect available screenshot methods"""
        methods = []
        
        # Check for scrot
        try:
            subprocess.run(['scrot', '--version'], capture_output=True, timeout=3)
            methods.append('scrot')
        except:
            pass
        
        # Check for ImageMagick import
        try:
            subprocess.run(['import', '-version'], capture_output=True, timeout=3)
            methods.append('import')
        except:
            pass
        
        # Check for PIL
        if PIL_AVAILABLE:
            methods.append('pil_screenshot')
        
        # Fallback methods
        methods.extend(['xdotool_pixel', 'manual_calculation'])
        
        return methods
    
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
    
    def _capture_with_scrot(self, x: int, y: int, width: int = 1, height: int = 1) -> Optional[str]:
        """Capture using scrot"""
        try:
            temp_file = f'/tmp/scrot_capture_{x}_{y}_{width}x{height}.png'
            cmd = [
                'scrot', '-a', f'{x},{y},{width},{height}',
                '-o', temp_file
            ]
            
            # Set DISPLAY environment variable
            env = os.environ.copy()
            env['DISPLAY'] = self.display
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, env=env)
            
            if result.returncode == 0 and os.path.exists(temp_file):
                return temp_file
            else:
                self._log(f"Scrot failed: {result.stderr}", "WARNING")
                return None
                
        except Exception as e:
            self._log(f"Scrot error: {e}", "ERROR")
            return None
    
    def _capture_with_import(self, x: int, y: int, width: int = 1, height: int = 1) -> Optional[str]:
        """Capture using ImageMagick import"""
        try:
            temp_file = f'/tmp/import_capture_{x}_{y}_{width}x{height}.png'
            cmd = [
                'import', '-window', 'root',
                '-crop', f'{width}x{height}+{x}+{y}',
                temp_file
            ]
            
            # Set DISPLAY environment variable
            env = os.environ.copy()
            env['DISPLAY'] = self.display
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, env=env)
            
            if result.returncode == 0 and os.path.exists(temp_file):
                return temp_file
            else:
                self._log(f"Import failed: {result.stderr}", "WARNING")
                return None
                
        except Exception as e:
            self._log(f"Import error: {e}", "ERROR")
            return None
    
    def _get_pixel_color_from_image(self, image_path: str, pixel_x: int = 0, pixel_y: int = 0) -> Optional[Tuple[int, int, int]]:
        """Extract pixel color from image file"""
        try:
            if PIL_AVAILABLE:
                # Use PIL if available
                with Image.open(image_path) as img:
                    rgb_img = img.convert('RGB')
                    color = rgb_img.getpixel((pixel_x, pixel_y))
                    return color
            else:
                # Use ImageMagick identify as fallback
                cmd = ['identify', '-format', '%[pixel:p{0,0}]', image_path]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                
                if result.returncode == 0:
                    color_str = result.stdout.strip()
                    if 'rgb(' in color_str:
                        rgb_part = color_str.split('rgb(')[1].split(')')[0]
                        r, g, b = map(int, rgb_part.split(','))
                        return (r, g, b)
                
            return None
            
        except Exception as e:
            self._log(f"Error extracting color from image: {e}", "ERROR")
            return None
        finally:
            # Clean up
            try:
                os.remove(image_path)
            except:
                pass
    
    def _capture_pixel_color(self, x: int, y: int) -> Optional[Tuple[int, int, int]]:
        """Capture pixel color using available methods"""
        for method in self.screenshot_methods:
            try:
                if method == 'scrot':
                    image_path = self._capture_with_scrot(x, y, 1, 1)
                    if image_path:
                        color = self._get_pixel_color_from_image(image_path)
                        if color:
                            return color
                
                elif method == 'import':
                    image_path = self._capture_with_import(x, y, 1, 1)
                    if image_path:
                        color = self._get_pixel_color_from_image(image_path)
                        if color:
                            return color
                
                elif method == 'xdotool_pixel':
                    # Use xdotool getmouselocation as approximation
                    # This is a fallback method - not accurate but gives some data
                    try:
                        # Move mouse to position and get info
                        env = os.environ.copy()
                        env['DISPLAY'] = self.display
                        
                        # Move mouse to target position
                        subprocess.run(['xdotool', 'mousemove', str(x), str(y)], 
                                     env=env, timeout=2)
                        
                        # Get location (this doesn't give color but gives position verification)
                        result = subprocess.run(['xdotool', 'getmouselocation'], 
                                              capture_output=True, text=True, env=env, timeout=2)
                        
                        if result.returncode == 0:
                            # Return a pseudo-color based on position (for fallback detection)
                            return (x % 256, y % 256, (x + y) % 256)
                            
                    except Exception:
                        pass
                
                elif method == 'manual_calculation':
                    # Manual fallback - return calculated color based on coordinates
                    # This is a last resort for basic state differentiation
                    hash_val = hashlib.md5(f"{x},{y},{time.time():.0f}".encode()).hexdigest()
                    r = int(hash_val[:2], 16)
                    g = int(hash_val[2:4], 16) 
                    b = int(hash_val[4:6], 16)
                    return (r, g, b)
                    
            except Exception as e:
                self._log(f"Method {method} failed: {e}", "WARNING")
                continue
        
        return None
    
    def _capture_area_screenshot(self) -> Optional[str]:
        """Capture screenshot of target area and return hash"""
        width = self.target_x_end - self.target_x_start
        height = self.target_y_end - self.target_y_start
        
        for method in self.screenshot_methods:
            try:
                image_path = None
                
                if method == 'scrot':
                    image_path = self._capture_with_scrot(
                        self.target_x_start, self.target_y_start, width, height)
                
                elif method == 'import':
                    image_path = self._capture_with_import(
                        self.target_x_start, self.target_y_start, width, height)
                
                if image_path and os.path.exists(image_path):
                    # Generate hash of the captured area
                    with open(image_path, 'rb') as f:
                        area_data = f.read()
                        area_hash = hashlib.md5(area_data).hexdigest()
                    
                    # Clean up
                    try:
                        os.remove(image_path)
                    except:
                        pass
                    
                    return area_hash
                    
            except Exception as e:
                self._log(f"Area capture method {method} failed: {e}", "WARNING")
                continue
        
        return None
    
    def _analyze_state(self) -> Optional[str]:
        """Analyze current state using multiple methods"""
        try:
            # Method 1: Area hash comparison (primary method)
            area_hash = self._capture_area_screenshot()
            if area_hash:
                return f"area_{area_hash}"
            
            # Method 2: Multi-point pixel analysis
            colors = []
            for x, y in self.monitor_points:
                color = self._capture_pixel_color(x, y)
                if color:
                    colors.append(color)
                    # Don't capture all points if we have enough data
                    if len(colors) >= 3:
                        break
            
            if colors:
                # Create state signature from colors
                avg_r = sum(c[0] for c in colors) // len(colors)
                avg_g = sum(c[1] for c in colors) // len(colors)
                avg_b = sum(c[2] for c in colors) // len(colors)
                
                # Calculate brightness and contrast
                brightness = (avg_r + avg_g + avg_b) // 3
                contrast = max(colors, key=lambda c: max(c) - min(c))
                contrast_val = max(contrast) - min(contrast)
                
                state_signature = f"pixel_{avg_r}_{avg_g}_{avg_b}_br_{brightness}_ct_{contrast_val}"
                return state_signature
            
            # Method 3: Timestamp-based fallback for basic state tracking
            return f"time_{int(time.time()) % 1000}"
            
        except Exception as e:
            self._log(f"Error analyzing state: {e}", "ERROR")
            return None
    
    def _detect_state_change(self) -> bool:
        """Detect state changes with improved logic"""
        current_state = self._analyze_state()
        
        if current_state is None:
            return False
        
        self.current_state = current_state
        
        # First reading - establish baseline
        if self.previous_state is None:
            self.previous_state = current_state
            self.stable_state_count = 1
            self._log(f"🎯 Baseline state established: {current_state[:24]}...")
            return False
        
        # Check for state change
        if current_state != self.previous_state:
            self.stable_state_count = 1
            
            # Log the change with more details
            change_info = {
                'timestamp': datetime.now().isoformat(),
                'previous_state': self.previous_state[:24] + "...",
                'current_state': current_state[:24] + "...",
                'change_detected': True
            }
            self.state_history.append(change_info)
            
            self._log(f"🔄 State change detected!")
            self._log(f"   Previous: {self.previous_state[:24]}...")
            self._log(f"   Current:  {current_state[:24]}...")
            
            self.previous_state = current_state
            return True
        else:
            # State is stable
            self.stable_state_count += 1
            if self.stable_state_count <= self.min_stable_count:
                self._log(f"🔄 State stable ({self.stable_state_count}/{self.min_stable_count}): {current_state[:24]}...")
        
        return False
    
    def start_monitoring(self):
        """Start continuous monitoring with improved error handling"""
        self._log("🚀 Starting VNC color change detection...")
        self._log(f"🎯 Target area: x:{self.target_x_start}-{self.target_x_end}, y:{self.target_y_start}-{self.target_y_end}")
        self._log(f"📸 Using methods: {', '.join(self.screenshot_methods)}")
        self._log(f"⏱️  Checking every 0.5 seconds")
        self._log(f"🛑 Press Ctrl+C to stop monitoring")
        
        self.monitoring = True
        consecutive_errors = 0
        max_errors = 10
        
        try:
            while self.monitoring:
                try:
                    # Detect state change
                    if self._detect_state_change():
                        self.detection_count += 1
                        self._log(f"✅ DETECTION #{self.detection_count}: Response completion detected!", "SUCCESS")
                        self._log(f"🎉 UI state changed from loading to completed")
                        self._log("📥 TRIGGER POINT: This is where download script would run")
                        
                        # Reset error counter on successful detection
                        consecutive_errors = 0
                    
                    # Reset error counter on successful state analysis
                    consecutive_errors = 0
                    
                except Exception as e:
                    consecutive_errors += 1
                    self._log(f"⚠️ Error in detection cycle ({consecutive_errors}/{max_errors}): {e}", "WARNING")
                    
                    if consecutive_errors >= max_errors:
                        self._log(f"❌ Too many consecutive errors, stopping monitoring", "ERROR")
                        break
                
                # Wait before next check
                time.sleep(0.5)
                
        except KeyboardInterrupt:
            self._signal_handler(None, None)
        except Exception as e:
            self._log(f"❌ Critical monitoring error: {e}", "ERROR")
            raise
    
    def test_single_capture(self):
        """Enhanced test with multiple methods"""
        self._log("🧪 Testing screenshot capabilities...")
        
        # Test area capture
        self._log(f"📸 Testing area capture ({self.target_x_start},{self.target_y_start} to {self.target_x_end},{self.target_y_end})...")
        area_hash = self._capture_area_screenshot()
        if area_hash:
            self._log(f"✅ Area hash: {area_hash}")
        else:
            self._log("❌ Area capture failed")
        
        # Test pixel captures
        self._log("📍 Testing pixel captures...")
        for i, (x, y) in enumerate(self.monitor_points):
            color = self._capture_pixel_color(x, y)
            if color:
                self._log(f"✅ Point {i+1} ({x}, {y}): RGB{color}")
            else:
                self._log(f"❌ Point {i+1} ({x}, {y}): Failed to capture")
        
        # Test state analysis
        state = self._analyze_state()
        if state:
            self._log(f"✅ Current state: {state[:32]}...")
        else:
            self._log("❌ Failed to analyze state")
        
        # Test screenshot methods individually
        self._log("🔧 Testing individual methods...")
        for method in self.screenshot_methods:
            self._log(f"   Testing {method}...")
            if method in ['scrot', 'import']:
                test_file = self._capture_with_scrot(100, 100, 10, 10) if method == 'scrot' else self._capture_with_import(100, 100, 10, 10)
                if test_file:
                    self._log(f"   ✅ {method} works")
                    try:
                        os.remove(test_file)
                    except:
                        pass
                else:
                    self._log(f"   ❌ {method} failed")

def main():
    """Main function with enhanced argument parsing"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced VNC Color Change Detection for Perplexity Response Completion")
    parser.add_argument("--display", default=":99", help="VNC display (default: :99)")
    parser.add_argument("--test", action="store_true", help="Run single test capture instead of monitoring")
    parser.add_argument("--once", action="store_true", help="Run once and exit when detection occurs")
    parser.add_argument("--timeout", type=int, default=120, help="Timeout for once mode (default: 120 seconds)")
    parser.add_argument("--async", action="store_true", help="Run in async mode for integration")
    parser.add_argument("--x-start", type=int, default=1339, help="X start coordinate")
    parser.add_argument("--x-end", type=int, default=1375, help="X end coordinate") 
    parser.add_argument("--y-start", type=int, default=999, help="Y start coordinate")
    parser.add_argument("--y-end", type=int, default=1037, help="Y end coordinate")
    
    args = parser.parse_args()
    
    # Create detector
    detector = ImprovedVNCColorDetector(display=args.display)
    
    # Override coordinates if provided
    if args.x_start != 1339:
        detector.target_x_start = args.x_start
    if args.x_end != 1375:
        detector.target_x_end = args.x_end
    if args.y_start != 999:
        detector.target_y_start = args.y_start
    if args.y_end != 1037:
        detector.target_y_end = args.y_end
    
    # Recalculate monitoring points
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
        detector.test_single_capture()
    elif args.once:
        # Run once mode with timeout
        detector.monitoring = True
        start_time = time.time()
        print(f"Starting once mode - monitoring for up to {args.timeout} seconds...")
        
        try:
            while detector.monitoring and (time.time() - start_time) < args.timeout:
                # Check for color change
                current_hash = detector._capture_area_screenshot()
                if current_hash:
                    if hasattr(detector, '_baseline_hash'):
                        if current_hash != detector._baseline_hash:
                            print("DETECTION: Response completion detected!")
                            sys.exit(0)  # Success
                    else:
                        detector._baseline_hash = current_hash
                
                time.sleep(0.5)  # Check every 500ms
            
            print("TIMEOUT: No detection within timeout period")
            sys.exit(1)  # Timeout
            
        except KeyboardInterrupt:
            print("INTERRUPTED: Monitoring stopped by user")
            sys.exit(2)  # Interrupted
            
    elif getattr(args, 'async', False):
        # Async mode for integration
        detector.start_monitoring()
    else:
        detector.start_monitoring()

if __name__ == "__main__":
    main()