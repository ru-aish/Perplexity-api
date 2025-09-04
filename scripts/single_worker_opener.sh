#!/bin/bash

unset WAYLAND_DISPLAY
unset XDG_SESSION_TYPE

echo "🚀 Starting Single Perplexity Worker (Searcher1)..."

# Set display
export DISPLAY=:99

# Check if Firefox is already running
if pgrep -f "firefox" > /dev/null; then
    echo "🔄 Firefox already running, setting up Searcher1 tab..."
    
    # Make fullscreen and activate
    DISPLAY=:99 xdotool search --onlyvisible --name "firefox" windowactivate
    sleep 1
    DISPLAY=:99 xdotool key F11
    sleep 1
    
    # Create/Navigate to Searcher1 tab
    DISPLAY=:99 xdotool key "ctrl+l"        # Focus address bar
    sleep 0.5
    DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher1&model=gpt5&incognito"
    DISPLAY=:99 xdotool key "Return"
    sleep 5
    
    echo "✅ Searcher1 tab configured in existing Firefox"
else
    echo "🌐 Starting new Firefox instance with Searcher1..."
    
    # Launch Firefox with new instance
    DISPLAY=:99 firefox --new-instance --no-remote &
    sleep 3
    DISPLAY=:99 xdotool key "Return"
    sleep 1
    
    # Make fullscreen and activate
    DISPLAY=:99 xdotool key F11
    DISPLAY=:99 xdotool search --onlyvisible --name "firefox" windowactivate
    sleep 1
    
    # Navigate to Searcher1 Perplexity URL
    DISPLAY=:99 xdotool key "ctrl+l"        # Focus address bar
    sleep 0.5
    DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher1&model=gpt5&incognito"
    DISPLAY=:99 xdotool key "Return"
    sleep 5
    
    echo "✅ New Firefox instance created with Searcher1"
fi

echo "✅ Single worker (Searcher1) initialized successfully"
echo "📋 Worker configuration:"
echo "   Searcher1 = https://www.perplexity.ai/#?q=searcher1&model=gpt5&incognito"