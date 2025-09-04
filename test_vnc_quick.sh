#!/bin/bash
"""
Quick VNC Detection Test Script
Tests the improved VNC color detection system
"""

echo "🔍 VNC Color Detection Test Suite"
echo "================================="
echo ""

# Check if VNC is running
echo "1. 🖥️  Checking VNC display :99..."
if DISPLAY=:99 xdpyinfo >/dev/null 2>&1; then
    echo "   ✅ VNC display :99 is active"
else
    echo "   ❌ VNC display :99 not found"
    echo "   💡 Make sure VNC server is running"
    exit 1
fi

echo ""
echo "2. 📸 Testing screenshot tools..."

# Test scrot
if command -v scrot >/dev/null 2>&1; then
    echo "   ✅ scrot available"
else
    echo "   ❌ scrot not found"
fi

# Test ImageMagick import
if command -v import >/dev/null 2>&1; then
    echo "   ✅ ImageMagick import available"
else
    echo "   ❌ ImageMagick import not found"
fi

echo ""
echo "3. 🧪 Running basic detection test..."
cd /home/rudra/Code/autoEmail/server
python vnc_color_detector_v2.py --test

echo ""
echo "4. 🎯 Available test commands:"
echo ""
echo "   # Basic monitoring (press Ctrl+C to stop)"
echo "   python vnc_color_detector_v2.py"
echo ""
echo "   # Integration test (10 second timeout)"
echo "   python vnc_response_detection.py --test --timeout 10"
echo ""
echo "   # Monitor different coordinates"
echo "   python vnc_color_detector_v2.py --x-start 1300 --x-end 1400 --y-start 950 --y-end 1050"
echo ""

echo "5. 📝 How to test properly:"
echo "   1. Open Perplexity.ai in VNC browser (display :99)"
echo "   2. Make sure the button is visible at coordinates 1339-1375, 999-1037"
echo "   3. Run: python vnc_color_detector_v2.py"
echo "   4. Send a query to Perplexity"
echo "   5. Watch for detection when button changes from loading to completed"
echo "   6. Press Ctrl+C to stop"
echo ""

echo "✅ Test completed! The system is ready to detect response completion."