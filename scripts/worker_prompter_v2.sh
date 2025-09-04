#!/bin/bash

# AutoEmail Worker Prompter Script - SIMPLIFIED V2
# Usage: ./worker_prompter_v2.sh <worker_id> <prompt_text>
# 
# SIMPLIFIED FEATURES:
# - Uses clipboard transfer for speed
# - Direct execution without signal files
# - Simple echo completion message
# - Main script handles all timing

if [ -z "$1" ] || [ -z "$2" ]; then
    echo "Usage: $0 <worker_id> <prompt_text>"
    echo "Example: $0 1 'Write an email to John about partnership'"
    exit 1
fi

worker_id="$1"
prompt_text="$2"

echo "🚀 Sending prompt to Worker $worker_id (Simplified v2 - direct execution)..."

# Set display
export DISPLAY=:99

# Step 1: Activate Firefox window with timeout
echo "🔄 Activating Firefox window..."
timeout 3 xdotool search --class "firefox" windowactivate
sleep 0.3

# Step 2: Switch to worker-specific tab (Alt+1, Alt+2, etc.)
echo "🔄 Switching to Alt+$worker_id..."
timeout 3 xdotool key "alt+$worker_id"
sleep 0.5

xdotool mousemove 1785 455
xdotool click 1
sleep 0.5


# Step 4: Type forward slash to focus prompt bar (CRITICAL)
echo "💬 Typing forward slash to focus prompt bar..."
timeout 3 xdotool type "/"
sleep 0.3


# Step 3: Clear any existing input and start fresh
echo "🧹 Clearing input field..."
timeout 3 xdotool key "ctrl+a"
sleep 0.1
timeout 3 xdotool key "Delete"
sleep 0.2

# Step 5: Use clipboard + Ctrl+V for fast prompt input (MUCH FASTER)
echo "📝 Setting prompt to clipboard and pasting..."
DISPLAY=:99 echo "$prompt_text" | DISPLAY=:99 xclip -selection clipboard
sleep 0.1
timeout 3 xdotool key "ctrl+v"
sleep 0.3

# Step 6: Submit the prompt
echo "↵ Submitting prompt..."
timeout 3 xdotool key "Return"

# Step 8: Simple completion message
echo "✅ Worker $worker_id: Task execution completed!"

exit 0