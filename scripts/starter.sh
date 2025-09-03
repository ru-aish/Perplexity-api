#!/bin/bash

echo "--- Starting Virtual GUI Environment ---"

# --- 1. Clean up any old processes or locks (just in case) ---
echo "Cleaning up old processes..."
killall Xvnc openbox autocutsel firefox 2>/dev/null
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99 2>/dev/null

# --- 2. Start the Virtual Display and VNC Server on :99 ---
echo "Starting VNC server on display :99..."
Xvnc :99 -geometry 1920x1080 -SecurityTypes None &
sleep 1 # Wait a moment for the server to initialize

# --- 3. Start the Window Manager and other utilities ---
echo "Starting Openbox window manager..."
DISPLAY=:99 openbox &

echo "Starting clipboard utility..."
# Skip autocutsel if not available
if command -v autocutsel >/dev/null 2>&1; then
    DISPLAY=:99 autocutsel -fork
else
    echo "autocutsel not found, skipping clipboard utility"
fi

echo "--- Environment is READY ---"
echo "You can now connect your VNC Viewer to: YOUR_SERVER_IP:5999"
echo "Or locally to: localhost:5999"
echo "Then, launch your browser or scripts using 'DISPLAY=:99 ./your_script.sh'"
