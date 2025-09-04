#!/bin/bash

# Single Worker Download Script
# Purpose: Download content from the single Firefox Perplexity tab

if [ -z "$1" ]; then
    echo "Usage: $0 <searcher_name>"
    echo "Example: $0 Searcher1"
    exit 1
fi

searcher_name="$1"

echo "🔄 Downloading content from $searcher_name..."

# Set display
export DISPLAY=:99

# Find Firefox window (since we only have one worker, we can use the Firefox window directly)
window_id=$(xdotool search --onlyvisible --class "firefox" | head -1)

if [ -z "$window_id" ]; then
    echo "❌ Cannot find Firefox window"
    exit 1
fi

echo "✅ Found Firefox window ID: $window_id"

# Activate the window
xdotool windowactivate "$window_id"
sleep 0.5

# Bring window to foreground
xdotool windowraise "$window_id"
sleep 0.5

# Focus on the window
xdotool windowfocus "$window_id"
sleep 0.5

# Since we only have one tab (Searcher1), we don't need to switch tabs
# Just perform the download clicks

xdotool mousemove 1881 47
sleep 0.5
xdotool click 1
sleep 0.5

xdotool mousemove 1710 235
sleep 0.5
xdotool click 1
sleep 0.5


echo "✅ Content downloaded from $searcher_name"