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

# Step 1: Copy prompt to clipboard
echo "📋 Copying prompt to clipboard..."
echo "$prompt_text" | xclip -selection clipboard
sleep 0.2

# Step 2: Activate Firefox window
xdotool search --class "firefox" windowactivate
sleep 0.3

# Step 3: Switch to worker-specific tab (Alt+1, Alt+2, etc.)
echo "🔄 Switching to Alt+$worker_id..."
xdotool key "alt+$worker_id"
sleep 0.8

# Step 4: Clear any existing input and start fresh
echo "🧹 Clearing input field..."
xdotool key "ctrl+a"
sleep 0.1
xdotool key "Delete"
sleep 0.3

# Step 5: Type forward slash to focus prompt bar (CRITICAL)
echo "💬 Typing forward slash to focus prompt bar..."
xdotool type "/"
sleep 0.5

# Step 6: Paste the prompt from clipboard (MUCH FASTER)
echo "📝 Pasting prompt from clipboard..."
xdotool key "ctrl+v"
echo "⏳ Waiting 0.5 seconds after paste..."
sleep 0.5

# Step 7: Submit the prompt (Ctrl+Return first, then Return)
echo "↵ Submitting prompt..."
xdotool key "ctrl+Return"
sleep 0.1
xdotool key "Return"

# Step 8: Simple completion message
echo "✅ Worker $worker_id: Task execution completed!"

exit 0