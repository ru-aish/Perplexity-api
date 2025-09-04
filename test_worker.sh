#!/bin/bash

# Test worker script with minimal operations and timeouts
export DISPLAY=:99

echo "Testing worker script..."

# Use timeouts for each step
timeout 3 xdotool search --class firefox windowactivate
echo "Step 1: Window activate - $?"

timeout 3 xdotool key alt+1
echo "Step 2: Tab switch - $?"

timeout 3 xdotool key ctrl+a
echo "Step 3: Select all - $?"

timeout 3 xdotool key Delete
echo "Step 4: Delete - $?"

timeout 3 xdotool type "/"
echo "Step 5: Type slash - $?"

timeout 3 xdotool type "test prompt"
echo "Step 6: Type prompt - $?"

timeout 3 xdotool key Return
echo "Step 7: Submit - $?"

echo "✅ Test completed!"