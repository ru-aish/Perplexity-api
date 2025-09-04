#!/bin/bash

# Enhanced saver.sh for AutoEmail v5.1
# Purpose: Navigate to specific worker tab and copy all content

if [ -z "$1" ]; then
    echo "Usage: $0 <searcher_name>"
    echo "Example: $0 Searcher1"
    exit 1
fi

searcher_name="$1"

echo "🔄 Switching to $searcher_name and copying content..."

# Set display
export DISPLAY=:99

# Find the window with the searcher name
window_id=$(xdotool search --onlyvisible --name "$searcher_name" | head -1)

if [ -z "$window_id" ]; then
    echo "❌ Cannot find window for $searcher_name"
    exit 1
fi

echo "✅ Found window ID: $window_id"

# Activate the window
xdotool windowactivate "$window_id"
sleep 0.5

# Bring window to foreground
xdotool windowraise "$window_id"
sleep 0.5

# Focus on the window
xdotool windowfocus "$window_id"
sleep 0.5

xdotool mousemove 1881 47
sleep 0.5
xdotool click 1
sleep 0.5

xdotool mousemove 1710 235
sleep 0.5
xdotool click 1
sleep 0.5


echo "✅ Content downloaded from $searcher_name"