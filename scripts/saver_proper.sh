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

# Select all content (Ctrl+A)
xdotool key --window "$window_id" ctrl+a
sleep 0.5

# Copy to clipboard (Ctrl+C)
xdotool key --window "$window_id" ctrl+c
sleep 0.3

echo "✅ Content copied to clipboard from $searcher_name"