#!/bin/bash

unset WAYLAND_DISPLAY
unset XDG_SESSION_TYPE

# Launch Firefox with direct Perplexity URLs with incognito mode
DISPLAY=:99 firefox --new-instance --no-remote &
sleep 3
DISPLAY=:99 xdotool key "Return"
sleep 1


# Make fullscreen and activate
DISPLAY=:99 xdotool key F11
DISPLAY=:99 xdotool search --onlyvisible --name "firefox" windowactivate
sleep 1

# Tab 1 (Searcher1) - Current tab with grok4 URL format
DISPLAY=:99 xdotool key "ctrl+l"        # Focus address bar
sleep 0.5
DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher1&model=gpt5&incognito"
DISPLAY=:99 xdotool key "Return"
sleep 5

# Tab 2 (Searcher2) - New tab with grok4 URL format
DISPLAY=:99 xdotool key "ctrl+t"           # New tab
DISPLAY=:99 xdotool key "ctrl+l"           # Focus address bar
sleep 0.5
DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher2&model=gpt5&incognito"
DISPLAY=:99 xdotool key "Return"
sleep 5

# Tab 3 (Searcher3) - New tab with grok4 URL format
DISPLAY=:99 xdotool key "ctrl+t"           # New tab
DISPLAY=:99 xdotool key "ctrl+l"           # Focus address bar
sleep 0.5
DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher3&model=gpt5&incognito"
DISPLAY=:99 xdotool key "Return"
sleep 5

# Tab 4 (Searcher4) - New tab with grok4 URL format
DISPLAY=:99 xdotool key "ctrl+t"           # New tab
DISPLAY=:99 xdotool key "ctrl+l"           # Focus address bar
sleep 0.5
DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher4&model=gpt5&incognito"
DISPLAY=:99 xdotool key "Return"
sleep 5

# Tab 5 (Searcher5) - New tab with grok4 URL format
DISPLAY=:99 xdotool key "ctrl+t"           # New tab
DISPLAY=:99 xdotool key "ctrl+l"           # Focus address bar
sleep 0.5
DISPLAY=:99 xdotool type "https://www.perplexity.ai/#?q=searcher5&model=gpt5&incognito"
DISPLAY=:99 xdotool key "Return"
sleep 5

# Go back to first tab
DISPLAY=:99 xdotool key "alt+1"

echo "✅ Firefox setup complete with 5 Perplexity searcher tabs (incognito mode)"
echo "📋 Tab mapping with new URL format:"
echo "   Alt+1 = Searcher1 (https://www.perplexity.ai/#?q=searcher1&model=gpt5&incognito)"
echo "   Alt+2 = Searcher2 (https://www.perplexity.ai/#?q=searcher2&model=gpt5&incognito)"
echo "   Alt+3 = Searcher3 (https://www.perplexity.ai/#?q=searcher3&model=gpt5&incognito)"
echo "   Alt+4 = Searcher4 (https://www.perplexity.ai/#?q=searcher4&model=gpt5&incognito)"
echo "   Alt+5 = Searcher5 (https://www.perplexity.ai/#?q=searcher5&model=gpt5&incognito)"
